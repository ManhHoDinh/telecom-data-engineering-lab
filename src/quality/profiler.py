"""Dataset profiler for Phase 1 fundamentals and Phase 4 observability."""

import csv
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


@dataclass
class ColumnProfile:
    name: str
    total_rows: int
    null_count: int
    null_pct: float
    distinct_count: int
    sample_values: list[str]


@dataclass
class DatasetProfile:
    dataset_name: str
    row_count: int
    duplicate_rows: int
    columns: list[ColumnProfile]


def _load_records(path: Path) -> list[dict[str, Any]]:
    if path.suffix == ".csv":
        with path.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))
    if path.suffix == ".jsonl":
        records: list[dict[str, Any]] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    records.append(json.loads(line))
        return records
    raise ValueError(f"Unsupported file format for profiling: {path}")


def profile_file(path: Path) -> DatasetProfile:
    """Compute row count, exact duplicate count, and per-column null/distinct stats."""
    rows = _load_records(path)
    total = len(rows)
    if total == 0:
        return DatasetProfile(path.name, 0, 0, [])

    all_keys = list(dict.fromkeys(k for row in rows for k in row.keys()))
    seen_serialized: set[str] = set()
    dup_count = 0
    for row in rows:
        sig = json.dumps(row, sort_keys=True, ensure_ascii=False)
        if sig in seen_serialized:
            dup_count += 1
        else:
            seen_serialized.add(sig)

    col_profiles: list[ColumnProfile] = []
    for col in all_keys:
        vals = [row.get(col) for row in rows]
        nulls = sum(1 for v in vals if v is None or v == "")
        non_null = [str(v) for v in vals if v is not None and v != ""]
        distinct = len(set(non_null))
        col_profiles.append(
            ColumnProfile(
                name=col,
                total_rows=total,
                null_count=nulls,
                null_pct=round((nulls / total) * 100.0, 2),
                distinct_count=distinct,
                sample_values=non_null[:3],
            )
        )

    return DatasetProfile(
        dataset_name=path.name,
        row_count=total,
        duplicate_rows=dup_count,
        columns=col_profiles,
    )
