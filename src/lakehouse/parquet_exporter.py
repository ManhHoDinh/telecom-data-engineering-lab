"""Export PostgreSQL Silver/Gold tables to Parquet and query via DuckDB."""

from pathlib import Path

import duckdb
import pandas as pd

from src.common.config import PROJECT_ROOT, Settings
from src.common.db import get_connection


LAKEHOUSE_TABLES = (
    ("gold", "dim_date"),
    ("gold", "dim_region"),
    ("gold", "dim_network_technology"),
    ("gold", "dim_cell"),
    ("gold", "dim_plan"),
    ("gold", "dim_customer"),
    ("gold", "dim_subscription"),
    ("gold", "fact_usage"),
    ("gold", "fact_recharge"),
    ("gold", "fact_network_events"),
    ("gold", "fact_network_performance"),
    ("gold", "fact_complaints"),
    ("gold", "fact_subscriber_snapshot"),
    ("silver", "network_sessions"),
)


def export_tables_to_parquet(
    settings: Settings,
    output_dir: Path | None = None,
) -> dict[str, Path]:
    """Export curated warehouse tables to Parquet files using PyArrow."""
    target_dir = output_dir or (PROJECT_ROOT / "data" / "processed" / "lakehouse")
    target_dir.mkdir(parents=True, exist_ok=True)
    exported: dict[str, Path] = {}

    with get_connection(settings) as conn:
        for schema_name, table_name in LAKEHOUSE_TABLES:
            with conn.cursor() as cur:
                cur.execute(f"SELECT * FROM {schema_name}.{table_name};")
                rows = cur.fetchall()
            df = pd.DataFrame(rows)
            out_path = target_dir / f"{schema_name}_{table_name}.parquet"
            df.to_parquet(out_path, engine="pyarrow", index=False)
            exported[f"{schema_name}.{table_name}"] = out_path

    return exported


def query_lakehouse_kpis(lakehouse_dir: Path | None = None) -> list[dict]:
    """Run an analytical DuckDB query directly over Parquet files without touching Postgres."""
    base = lakehouse_dir or (PROJECT_ROOT / "data" / "processed" / "lakehouse")
    con = duckdb.connect(database=":memory:")
    sql = f"""
    SELECT
        r.region_name,
        c.tech_code,
        COUNT(*) AS cell_days,
        ROUND(AVG(p.availability_pct), 2) AS avg_availability_pct,
        ROUND(AVG(p.avg_throughput_mbps), 2) AS avg_throughput_mbps,
        ROUND(AVG(p.congestion_pct), 2) AS avg_congestion_pct,
        SUM(p.outage_minutes) AS total_outage_minutes
    FROM read_parquet('{ (base / "gold_fact_network_performance.parquet").as_posix() }') AS p
    JOIN read_parquet('{ (base / "gold_dim_cell.parquet").as_posix() }') AS c
        ON p.cell_sk = c.cell_sk
    JOIN read_parquet('{ (base / "gold_dim_region.parquet").as_posix() }') AS r
        ON p.region_sk = r.region_sk
    GROUP BY r.region_name, c.tech_code
    ORDER BY r.region_name, c.tech_code;
    """
    res = con.execute(sql).fetchdf()
    con.close()
    return res.to_dict(orient="records")
