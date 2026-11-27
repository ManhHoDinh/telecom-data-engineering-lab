"""End-to-end reproducible ML pipeline runner (Clustering, Churn RF, Congestion RF, Forecasting)."""

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.classification.churn_and_congestion_rf import (
    train_and_score_churn,
    train_and_score_congestion,
)
from ml.clustering.customer_segmentation import run_customer_clustering
from ml.features.build_features import build_cell_congestion_features, build_customer_features
from ml.forecasting.traffic_and_revenue_forecast import run_traffic_forecast
from src.common.config import configure_logging, load_settings


def main() -> int:
    settings = load_settings()
    logger = configure_logging(settings.log_level)

    cust_df = build_customer_features(settings)
    cell_df = build_cell_congestion_features(settings)
    logger.info("Built features: %d customers, %d cell-day rows", len(cust_df), len(cell_df))

    clustering_res = run_customer_clustering(settings, cust_df)
    churn_res = train_and_score_churn(settings, cust_df)
    congestion_res = train_and_score_congestion(settings, cell_df)
    forecast_res = run_traffic_forecast(settings)

    report = {
        "clustering": clustering_res,
        "churn_random_forest": churn_res,
        "congestion_random_forest": congestion_res,
        "traffic_forecasting": forecast_res,
    }
    eval_path = PROJECT_ROOT / "ml" / "evaluation" / "ml_metrics_report.json"
    eval_path.parent.mkdir(parents=True, exist_ok=True)
    eval_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    logger.info("Clustering silhouette (K-Means): %s", clustering_res["scores"]["kmeans_silhouette"])
    logger.info("Churn RF ROC-AUC (test / CV5): %s / %s", churn_res["roc_auc_test"], churn_res["roc_auc_cv5_mean"])
    logger.info("Congestion RF F1 (test): %s", congestion_res["f1"])
    logger.info(
        "Traffic Forecast MAE (Baseline MA7 vs RF): %.2f GB vs %.2f GB",
        forecast_res["baseline_ma7_mae_gb"],
        forecast_res["rf_mae_gb"],
    )
    logger.info("Saved ML evaluation report to %s", eval_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
