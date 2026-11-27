"""Unit tests for the Phase 0 tiny synthetic telecom sample dataset."""

import csv
from pathlib import Path

from src.common.config import SAMPLE_DATA_DIR


def _read_csv(filename: str) -> list[dict[str, str]]:
    path: Path = SAMPLE_DATA_DIR / filename
    assert path.exists(), f"Missing sample file: {path}"
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_sample_files_are_non_empty() -> None:
    expected = [
        "regions.csv",
        "cell_towers.csv",
        "mobile_plans.csv",
        "customers.csv",
        "subscriptions.csv",
        "usage_records.csv",
    ]
    for name in expected:
        rows = _read_csv(name)
        assert len(rows) > 0, f"{name} should not be empty"


def test_primary_keys_are_unique() -> None:
    pk_map = {
        "regions.csv": "region_id",
        "cell_towers.csv": "tower_id",
        "mobile_plans.csv": "plan_id",
        "customers.csv": "customer_id",
        "subscriptions.csv": "subscription_id",
        "usage_records.csv": "usage_id",
    }
    for filename, pk in pk_map.items():
        rows = _read_csv(filename)
        keys = [r[pk] for r in rows]
        assert all(keys), f"Blank primary key found in {filename}"
        assert len(keys) == len(set(keys)), f"Duplicate primary key found in {filename}"


def test_foreign_key_integrity_in_sample_csvs() -> None:
    region_ids = {r["region_id"] for r in _read_csv("regions.csv")}
    tower_ids = {r["tower_id"] for r in _read_csv("cell_towers.csv")}
    plan_ids = {r["plan_id"] for r in _read_csv("mobile_plans.csv")}
    customer_ids = {r["customer_id"] for r in _read_csv("customers.csv")}
    subscription_ids = {r["subscription_id"] for r in _read_csv("subscriptions.csv")}

    for tower in _read_csv("cell_towers.csv"):
        assert tower["region_id"] in region_ids

    for cust in _read_csv("customers.csv"):
        assert cust["region_id"] in region_ids

    for sub in _read_csv("subscriptions.csv"):
        assert sub["customer_id"] in customer_ids
        assert sub["plan_id"] in plan_ids

    for usage in _read_csv("usage_records.csv"):
        assert usage["subscription_id"] in subscription_ids
        assert usage["tower_id"] in tower_ids
        assert float(usage["data_mb"]) >= 0
        assert int(usage["voice_minutes"]) >= 0
        assert int(usage["sms_count"]) >= 0
        if usage["avg_throughput_mbps"] != "":
            assert float(usage["avg_throughput_mbps"]) >= 0
