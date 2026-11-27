"""Customer segmentation comparing K-Means, Hierarchical, DBSCAN, and PCA."""

from typing import Any

import pandas as pd
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.common.config import Settings
from src.common.db import get_connection


CLUSTER_FEATURE_COLS = [
    "total_data_mb",
    "total_revenue_vnd",
    "recharge_count",
    "tenure_days",
    "complaint_count",
    "drop_session_rate",
    "avg_throughput_mbps",
]


def run_customer_clustering(settings: Settings, df: pd.DataFrame) -> dict[str, Any]:
    """Run K-Means, Hierarchical, DBSCAN, and PCA, then persist segments to `ml.customer_segments`."""
    x_raw = df[CLUSTER_FEATURE_COLS].astype(float)
    scaler = StandardScaler()
    x_scaled = scaler.fit_transform(x_raw)

    kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
    km_labels = kmeans.fit_predict(x_scaled)

    hier = AgglomerativeClustering(n_clusters=4)
    hier_labels = hier.fit_predict(x_scaled)

    dbscan = DBSCAN(eps=1.6, min_samples=8)
    db_labels = dbscan.fit_predict(x_scaled)

    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(x_scaled)

    scores = {
        "kmeans_silhouette": round(float(silhouette_score(x_scaled, km_labels)), 4),
        "hierarchical_silhouette": round(float(silhouette_score(x_scaled, hier_labels)), 4),
        "pca_explained_variance_ratio": [round(float(v), 4) for v in pca.explained_variance_ratio_],
    }
    valid_db = db_labels != -1
    if len(set(db_labels[valid_db])) >= 2:
        scores["dbscan_silhouette_non_noise"] = round(
            float(silhouette_score(x_scaled[valid_db], db_labels[valid_db])), 4
        )
    else:
        scores["dbscan_silhouette_non_noise"] = None

    out = df[["customer_id", "segment", "total_data_mb", "total_revenue_vnd", "complaint_count"]].copy()
    out["cluster_id"] = km_labels
    out["pca_x"] = coords[:, 0].round(4)
    out["pca_y"] = coords[:, 1].round(4)

    with get_connection(settings) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ml.customer_segments (
                        customer_id VARCHAR(16) PRIMARY KEY,
                        commercial_segment VARCHAR(20),
                        cluster_id INTEGER NOT NULL,
                        pca_x DOUBLE PRECISION NOT NULL,
                        pca_y DOUBLE PRECISION NOT NULL,
                        total_data_mb DOUBLE PRECISION,
                        total_revenue_vnd DOUBLE PRECISION,
                        complaint_count INTEGER,
                        scored_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
                cur.execute("TRUNCATE TABLE ml.customer_segments;")
                cur.executemany(
                    """
                    INSERT INTO ml.customer_segments
                        (customer_id, commercial_segment, cluster_id, pca_x, pca_y,
                         total_data_mb, total_revenue_vnd, complaint_count)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                    """,
                    [
                        (
                            r.customer_id,
                            r.segment,
                            int(r.cluster_id),
                            float(r.pca_x),
                            float(r.pca_y),
                            float(r.total_data_mb),
                            float(r.total_revenue_vnd),
                            int(r.complaint_count),
                        )
                        for r in out.itertuples(index=False)
                    ],
                )

    cluster_profiles = (
        out.groupby("cluster_id", as_index=False)
        .agg(
            customers=("customer_id", "count"),
            avg_data_mb=("total_data_mb", "mean"),
            avg_revenue_vnd=("total_revenue_vnd", "mean"),
            avg_complaints=("complaint_count", "mean"),
        )
        .round(2)
        .to_dict(orient="records")
    )
    return {"scores": scores, "cluster_profiles": cluster_profiles}
