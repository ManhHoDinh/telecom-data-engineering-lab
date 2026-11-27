"""Random Forest classifiers for Customer Churn and Cell Congestion Risk."""

from typing import Any

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

from src.common.config import Settings
from src.common.db import get_connection


CHURN_FEATURES = [
    "tenure_days",
    "active_days",
    "total_data_mb",
    "avg_daily_data_mb",
    "avg_throughput_mbps",
    "drop_session_rate",
    "recharge_count",
    "total_revenue_vnd",
    "complaint_count",
]

CONGESTION_FEATURES = [
    "capacity_mbps",
    "is_weekend_int",
    "is_urban",
    "is_5g",
    "prev_congestion_pct",
    "prev_drop_rate_pct",
    "prev_throughput_mbps",
    "prev_outage_minutes",
    "rolling_3d_congestion",
]


def train_and_score_churn(settings: Settings, df: pd.DataFrame) -> dict[str, Any]:
    """Train RandomForestClassifier for churn prediction and persist scored probabilities."""
    x = df[CHURN_FEATURES].astype(float)
    y = df["is_churned"].astype(int)

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=6,
        min_samples_leaf=4,
        class_weight="balanced",
        random_state=42,
    )
    model.fit(x_train, y_train)

    y_pred = model.predict(x_test)
    y_prob = model.predict_proba(x_test)[:, 1]

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_auc = cross_val_score(model, x, y, cv=cv, scoring="roc_auc")

    all_probs = model.predict_proba(x)[:, 1]
    scored = pd.DataFrame(
        {
            "customer_id": df["customer_id"],
            "actual_churn": y,
            "churn_probability": all_probs.round(4),
            "risk_tier": pd.cut(
                all_probs, bins=[-0.01, 0.35, 0.65, 1.01], labels=["LOW", "MEDIUM", "HIGH"]
            ).astype(str),
        }
    )

    with get_connection(settings) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ml.churn_predictions (
                        customer_id VARCHAR(16) PRIMARY KEY,
                        actual_churn SMALLINT NOT NULL,
                        churn_probability DOUBLE PRECISION NOT NULL,
                        risk_tier VARCHAR(16) NOT NULL,
                        scored_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
                cur.execute("TRUNCATE TABLE ml.churn_predictions;")
                cur.executemany(
                    """
                    INSERT INTO ml.churn_predictions
                        (customer_id, actual_churn, churn_probability, risk_tier)
                    VALUES (%s, %s, %s, %s);
                    """,
                    [
                        (r.customer_id, int(r.actual_churn), float(r.churn_probability), r.risk_tier)
                        for r in scored.itertuples(index=False)
                    ],
                )

    importances = sorted(
        [
            {"feature": col, "importance": round(float(imp), 4)}
            for col, imp in zip(CHURN_FEATURES, model.feature_importances_)
        ],
        key=lambda d: d["importance"],
        reverse=True,
    )

    return {
        "train_rows": len(x_train),
        "test_rows": len(x_test),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc_test": round(float(roc_auc_score(y_test, y_prob)), 4),
        "roc_auc_cv5_mean": round(float(cv_auc.mean()), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "top_features": importances[:5],
    }


def train_and_score_congestion(settings: Settings, df: pd.DataFrame) -> dict[str, Any]:
    """Train temporal-split RandomForestClassifier for cell congestion risk prediction."""
    cutoff = df["metric_date"].quantile(0.75)
    train_df = df[df["metric_date"] <= cutoff].copy()
    test_df = df[df["metric_date"] > cutoff].copy()

    x_train = train_df[CONGESTION_FEATURES].astype(float)
    y_train = train_df["high_congestion_target"].astype(int)
    x_test = test_df[CONGESTION_FEATURES].astype(float)
    y_test = test_df["high_congestion_target"].astype(int)

    model = RandomForestClassifier(
        n_estimators=120,
        max_depth=6,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
    )
    model.fit(x_train, y_train)

    y_pred = model.predict(x_test)
    y_prob = model.predict_proba(x_test)[:, 1]

    test_df["predicted_prob"] = y_prob.round(4)
    test_df["predicted_high_congestion"] = y_pred.astype(int)

    with get_connection(settings) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ml.congestion_predictions (
                        cell_id VARCHAR(16) NOT NULL,
                        metric_date DATE NOT NULL,
                        actual_high_congestion SMALLINT NOT NULL,
                        predicted_prob DOUBLE PRECISION NOT NULL,
                        predicted_high_congestion SMALLINT NOT NULL,
                        PRIMARY KEY (cell_id, metric_date)
                    );
                    """
                )
                cur.execute("TRUNCATE TABLE ml.congestion_predictions;")
                cur.executemany(
                    """
                    INSERT INTO ml.congestion_predictions
                        (cell_id, metric_date, actual_high_congestion, predicted_prob, predicted_high_congestion)
                    VALUES (%s, %s, %s, %s, %s);
                    """,
                    [
                        (
                            r.cell_id,
                            r.metric_date.date().isoformat(),
                            int(r.high_congestion_target),
                            float(r.predicted_prob),
                            int(r.predicted_high_congestion),
                        )
                        for r in test_df.itertuples(index=False)
                    ],
                )

    roc = float(roc_auc_score(y_test, y_prob)) if len(set(y_test)) > 1 else None
    return {
        "train_rows": len(x_train),
        "test_rows": len(x_test),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc_test": round(roc, 4) if roc is not None else None,
    }
