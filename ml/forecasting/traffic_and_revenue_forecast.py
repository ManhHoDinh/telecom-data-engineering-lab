"""Time-series forecasting comparing 7-day moving average baseline vs RandomForest lag model."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

from src.common.config import Settings
from src.common.db import get_connection


def run_traffic_forecast(settings: Settings, test_horizon_days: int = 10) -> dict[str, Any]:
    """Forecast daily network data traffic (GB) and persist test predictions to `ml.traffic_forecasts`."""
    sql = """
    SELECT
        usage_date AS metric_date,
        ROUND(SUM(data_mb) / 1024.0, 2)::DOUBLE PRECISION AS total_data_gb
    FROM gold.fact_usage
    GROUP BY usage_date
    ORDER BY usage_date;
    """
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()

    df = pd.DataFrame(rows)
    df["metric_date"] = pd.to_datetime(df["metric_date"])
    df = df.sort_values("metric_date").reset_index(drop=True)

    df["dow"] = df["metric_date"].dt.dayofweek
    df["lag_1"] = df["total_data_gb"].shift(1)
    df["lag_2"] = df["total_data_gb"].shift(2)
    df["lag_7"] = df["total_data_gb"].shift(7)
    df["baseline_ma7"] = df["total_data_gb"].shift(1).rolling(7).mean()
    df_model = df.dropna().reset_index(drop=True)

    split_idx = max(7, len(df_model) - test_horizon_days)
    train_df = df_model.iloc[:split_idx].copy()
    test_df = df_model.iloc[split_idx:].copy()

    feat_cols = ["dow", "lag_1", "lag_2", "lag_7", "baseline_ma7"]
    rf = RandomForestRegressor(n_estimators=120, max_depth=5, random_state=42)
    rf.fit(train_df[feat_cols], train_df["total_data_gb"])

    test_df["rf_forecast_gb"] = rf.predict(test_df[feat_cols]).round(2)
    test_df["baseline_ma7"] = test_df["baseline_ma7"].round(2)

    y_true = test_df["total_data_gb"].to_numpy()
    y_base = test_df["baseline_ma7"].to_numpy()
    y_rf = test_df["rf_forecast_gb"].to_numpy()

    def _mape(actual: np.ndarray, pred: np.ndarray) -> float:
        mask = actual > 0
        return float(np.mean(np.abs((actual[mask] - pred[mask]) / actual[mask])) * 100.0)

    with get_connection(settings) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ml.traffic_forecasts (
                        metric_date DATE PRIMARY KEY,
                        actual_data_gb DOUBLE PRECISION NOT NULL,
                        baseline_ma7_gb DOUBLE PRECISION NOT NULL,
                        rf_forecast_gb DOUBLE PRECISION NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
                cur.execute("TRUNCATE TABLE ml.traffic_forecasts;")
                cur.executemany(
                    """
                    INSERT INTO ml.traffic_forecasts
                        (metric_date, actual_data_gb, baseline_ma7_gb, rf_forecast_gb)
                    VALUES (%s, %s, %s, %s);
                    """,
                    [
                        (
                            r.metric_date.date().isoformat(),
                            float(r.total_data_gb),
                            float(r.baseline_ma7),
                            float(r.rf_forecast_gb),
                        )
                        for r in test_df.itertuples(index=False)
                    ],
                )

    return {
        "train_days": len(train_df),
        "test_days": len(test_df),
        "baseline_ma7_mae_gb": round(float(mean_absolute_error(y_true, y_base)), 2),
        "baseline_ma7_mape_pct": round(_mape(y_true, y_base), 2),
        "rf_mae_gb": round(float(mean_absolute_error(y_true, y_rf)), 2),
        "rf_mape_pct": round(_mape(y_true, y_rf), 2),
    }
