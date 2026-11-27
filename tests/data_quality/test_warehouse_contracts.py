"""Data quality & reconciliation tests across Bronze, Silver, and Gold."""

from src.common.config import load_settings
from src.common.db import get_connection


def test_gold_kpi_ranges_and_reconciliation() -> None:
    settings = load_settings()
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT COUNT(*) AS bad_rows
                FROM gold.fact_network_performance
                WHERE availability_pct < 0 OR availability_pct > 100
                   OR drop_rate_pct < 0 OR drop_rate_pct > 100
                   OR congestion_pct < 0 OR congestion_pct > 100
                   OR avg_throughput_mbps < 0;
                """
            )
            assert int(cur.fetchone()["bad_rows"]) == 0

            cur.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM silver.usage_records) AS silver_usage,
                    (SELECT COUNT(*) FROM gold.fact_usage) AS gold_usage,
                    (SELECT COUNT(*) FROM silver.recharge_transactions) AS silver_rev,
                    (SELECT COUNT(*) FROM gold.fact_recharge) AS gold_rev;
                """
            )
            row = cur.fetchone()
            assert row["silver_usage"] == row["gold_usage"]
            assert row["silver_rev"] == row["gold_rev"]
