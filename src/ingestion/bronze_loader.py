"""Persist raw CSV and JSONL source files into PostgreSQL `bronze.raw_records`."""

import csv
import json
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb


def read_source_records(path: Path) -> list[dict[str, Any]]:
    """Read raw CSV or JSONL records preserving source strings."""
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {path}")
    if path.suffix == ".csv":
        with path.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))
    if path.suffix == ".jsonl":
        rows: list[dict[str, Any]] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    rows.append(json.loads(line))
        return rows
    raise ValueError(f"Unsupported source file suffix: {path.suffix}")


def persist_to_bronze(
    conn: psycopg.Connection,
    run_id: str,
    entity_name: str,
    source_file: Path,
    pk_col: str,
    rows: list[dict[str, Any]],
) -> int:
    """Append raw payload snapshots into `bronze.raw_records` for full auditability."""
    if not rows:
        return 0
    payloads = [
        (
            run_id,
            entity_name,
            str(r.get(pk_col)) if r.get(pk_col) else None,
            source_file.name,
            str(r.get("schema_version", "v1")),
            Jsonb(r),
        )
        for r in rows
    ]
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO bronze.raw_records
                (run_id, entity_name, record_key, source_file, schema_version, raw_payload)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            payloads,
        )
    return len(payloads)
