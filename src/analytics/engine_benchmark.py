"""Controlled benchmark comparing PostgreSQL, DuckDB (Parquet), and Pandas."""

from pathlib import Path
import time
from typing import Any

import duckdb
import pandas as pd

from src.common.config import PROJECT_ROOT, Settings
from src.common.db import get_connection


def run_engine_benchmark(
    settings: Settings,
    lakehouse_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Measure wall-clock execution time for identical aggregation + join workloads."""
    base = lakehouse_dir or (PROJECT_ROOT / "data" / "processed" / "lakehouse")
    sessions_pq = base / "silver_network_sessions.parquet"
    cells_pq = base / "gold_dim_cell.parquet"
    if not sessions_pq.exists() or not cells_pq.exists():
        raise FileNotFoundError("Run export_lakehouse.py before running engine benchmark.")

    results: list[dict[str, Any]] = []

    # 1. PostgreSQL SQL aggregation + join
    t0 = time.perf_counter()
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    c.region_name,
                    c.tech_code,
                    COUNT(*) AS sessions,
                    ROUND(SUM(s.data_mb), 2) AS total_data_mb,
                    ROUND(AVG(s.throughput_mbps), 2) AS avg_tp_mbps,
                    SUM(CASE WHEN s.dropped THEN 1 ELSE 0 END) AS dropped_sessions
                FROM silver.network_sessions AS s
                JOIN gold.dim_cell AS c ON s.tower_id = c.cell_id
                GROUP BY c.region_name, c.tech_code
                ORDER BY total_data_mb DESC;
                """
            )
            pg_rows = cur.fetchall()
    pg_ms = (time.perf_counter() - t0) * 1000.0
    results.append({"engine": "PostgreSQL 16 (Docker)", "rows_out": len(pg_rows), "elapsed_ms": round(pg_ms, 2)})

    # 2. DuckDB over Parquet
    t0 = time.perf_counter()
    con = duckdb.connect(database=":memory:")
    duck_df = con.execute(
        f"""
        SELECT
            c.region_name,
            c.tech_code,
            COUNT(*) AS sessions,
            ROUND(SUM(s.data_mb), 2) AS total_data_mb,
            ROUND(AVG(s.throughput_mbps), 2) AS avg_tp_mbps,
            SUM(CASE WHEN s.dropped THEN 1 ELSE 0 END) AS dropped_sessions
        FROM read_parquet('{sessions_pq.as_posix()}') AS s
        JOIN read_parquet('{cells_pq.as_posix()}') AS c ON s.tower_id = c.cell_id
        GROUP BY c.region_name, c.tech_code
        ORDER BY total_data_mb DESC;
        """
    ).fetchdf()
    con.close()
    duck_ms = (time.perf_counter() - t0) * 1000.0
    results.append({"engine": "DuckDB (Parquet)", "rows_out": len(duck_df), "elapsed_ms": round(duck_ms, 2)})

    # 3. Pandas in-memory
    t0 = time.perf_counter()
    df_s = pd.read_parquet(sessions_pq)
    df_c = pd.read_parquet(cells_pq)[["cell_id", "region_name", "tech_code"]]
    merged = df_s.merge(df_c, left_on="tower_id", right_on="cell_id", how="inner")
    pd_res = (
        merged.groupby(["region_name", "tech_code"], as_index=False)
        .agg(
            sessions=("session_id", "count"),
            total_data_mb=("data_mb", "sum"),
            avg_tp_mbps=("throughput_mbps", "mean"),
            dropped_sessions=("dropped", "sum"),
        )
        .sort_values("total_data_mb", ascending=False)
    )
    pd_ms = (time.perf_counter() - t0) * 1000.0
    results.append({"engine": "Pandas (Parquet)", "rows_out": len(pd_res), "elapsed_ms": round(pd_ms, 2)})

    return results
