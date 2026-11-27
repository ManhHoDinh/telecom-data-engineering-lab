"""End-to-end integration tests across ELT, dbt Gold, DuckDB Lakehouse, SQL solutions, and ML."""

from pathlib import Path

from src.analytics.engine_benchmark import run_engine_benchmark
from src.common.config import PROJECT_ROOT, load_settings
from src.common.db import get_connection
from src.lakehouse.parquet_exporter import query_lakehouse_kpis
from src.pipelines.telecom_elt import run_telecom_elt


def test_incremental_elt_is_idempotent_and_reconciles() -> None:
    settings = load_settings()
    raw_dir = PROJECT_ROOT / "data" / "raw" / "small"
    assert raw_dir.exists(), f"Missing generated dataset directory: {raw_dir}"

    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM silver.usage_records;")
            before_cnt = int(cur.fetchone()["cnt"])

    summary = run_telecom_elt(settings, input_dir=raw_dir, mode="incremental")
    assert summary.status == "SUCCEEDED"
    assert summary.rows_read == (
        summary.rows_loaded + summary.rows_quarantined + summary.duplicates_removed
    )

    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM silver.usage_records;")
            after_cnt = int(cur.fetchone()["cnt"])
    assert after_cnt == before_cnt


def test_gold_marts_and_ml_outputs_populated() -> None:
    settings = load_settings()
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            for tbl in (
                "gold.dim_customer",
                "gold.dim_cell",
                "gold.fact_usage",
                "gold.fact_network_performance",
                "gold.fact_subscriber_snapshot",
                "ml.customer_segments",
                "ml.churn_predictions",
                "ml.congestion_predictions",
                "ml.traffic_forecasts",
            ):
                cur.execute(f"SELECT COUNT(*) AS cnt FROM {tbl};")
                assert int(cur.fetchone()["cnt"]) > 0, f"{tbl} should be populated"


def test_reference_sql_solutions_execute_cleanly() -> None:
    settings = load_settings()
    sql_path: Path = PROJECT_ROOT / "sql" / "solutions" / "02_to_05_reference_solutions.sql"
    sql_text = sql_path.read_text(encoding="utf-8")
    statements = [s.strip() for s in sql_text.split(";") if s.strip() and not s.strip().startswith("--")]

    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            for stmt in statements:
                cur.execute(stmt)
                rows = cur.fetchall()
                assert len(rows) > 0


def test_duckdb_lakehouse_and_benchmark_work() -> None:
    settings = load_settings()
    kpis = query_lakehouse_kpis()
    assert len(kpis) > 0
    bench = run_engine_benchmark(settings)
    assert len(bench) == 3
    assert all(item["elapsed_ms"] > 0 for item in bench)
