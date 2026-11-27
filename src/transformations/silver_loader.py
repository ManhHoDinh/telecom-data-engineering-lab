"""Idempotent Silver layer upserts and Quarantine persistence."""

from pathlib import Path
import json
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from src.common.config import PROJECT_ROOT


def upsert_silver_rows(
    conn: psycopg.Connection,
    table_name: str,
    columns: tuple[str, ...],
    pk_col: str,
    rows: list[dict[str, Any]],
) -> int:
    """Execute idempotent PostgreSQL UPSERT (`ON CONFLICT DO UPDATE`)."""
    if not rows:
        return 0

    cols_sql = ", ".join(columns)
    placeholders = ", ".join(["%s"] * len(columns))
    update_cols = [c for c in columns if c != pk_col]
    updates_sql = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)
    sql = (
        f"INSERT INTO {table_name} ({cols_sql}) "
        f"VALUES ({placeholders}) "
        f"ON CONFLICT ({pk_col}) DO UPDATE SET {updates_sql};"
    )
    values = [tuple(row.get(col) for col in columns) for row in rows]
    with conn.cursor() as cur:
        cur.executemany(sql, values)
    return len(values)


def persist_quarantine(
    conn: psycopg.Connection,
    run_id: str,
    entity_name: str,
    quarantine_rows: list[dict[str, Any]],
    quarantine_dir: Path | None = None,
) -> int:
    """Write rejected records to both `silver.quarantine_records` and local JSONL."""
    if not quarantine_rows:
        return 0

    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO silver.quarantine_records
                (run_id, entity_name, record_key, reason, raw_payload)
            VALUES (%s, %s, %s, %s, %s);
            """,
            [
                (run_id, entity_name, q["record_key"], q["reason"], Jsonb(q["raw_payload"]))
                for q in quarantine_rows
            ],
        )

    out_dir = quarantine_dir or (PROJECT_ROOT / "data" / "quarantine")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{run_id}_{entity_name}.jsonl"
    with out_file.open("w", encoding="utf-8") as handle:
        for q in quarantine_rows:
            handle.write(json.dumps(q, ensure_ascii=False) + "\n")

    return len(quarantine_rows)
