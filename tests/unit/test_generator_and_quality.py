"""Unit tests for Phase 3 synthetic generator and Phase 4 data quality contracts."""

from pathlib import Path

import pytest

from src.data_generator.config import GeneratorConfig, HardwareGuardrailError, check_hardware_guardrail, load_preset_config
from src.data_generator.generator import generate_telecom_dataset
from src.quality.profiler import profile_file
from src.quality.validator import validate_and_clean


def test_generator_is_deterministic(tmp_path: Path) -> None:
    cfg = load_preset_config("tiny", seed=123)
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"

    sum_a = generate_telecom_dataset(cfg, output_dir=dir_a, inject_defects=True)
    sum_b = generate_telecom_dataset(cfg, output_dir=dir_b, inject_defects=True)

    assert sum_a.entity_counts == sum_b.entity_counts
    assert (dir_a / "usage_records.csv").read_text(encoding="utf-8") == (
        dir_b / "usage_records.csv"
    ).read_text(encoding="utf-8")


def test_generator_schema_evolution_v2_adds_fields(tmp_path: Path) -> None:
    cfg = load_preset_config("tiny", seed=77, schema_version="v2")
    out = tmp_path / "v2"
    generate_telecom_dataset(cfg, output_dir=out, inject_defects=False)
    prof = profile_file(out / "network_events.jsonl")
    col_names = {c.name for c in prof.columns}
    assert "firmware_version" in col_names
    assert "signal_rsrp_dbm" in col_names


def test_hardware_guardrail_blocks_large_on_low_disk(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class FakeDiskUsage:
        free = 1 * (1024**3)

    monkeypatch.setattr("src.data_generator.config.shutil.disk_usage", lambda _: FakeDiskUsage())
    cfg: GeneratorConfig = load_preset_config("large")
    with pytest.raises(HardwareGuardrailError):
        check_hardware_guardrail(cfg, tmp_path, force=False)


def test_quality_gate_deduplicates_normalizes_and_quarantines() -> None:
    raw = [
        {"usage_id": "USG-1", "tower_id": " twr-1 ", "usage_date": "2026/11/01", "data_mb": "120.5"},
        {"usage_id": "USG-1", "tower_id": "TWR-1", "usage_date": "2026-11-01", "data_mb": "120.5"},
        {"usage_id": "USG-2", "tower_id": "TWR-1", "usage_date": "2026-11-01", "data_mb": "-15.0"},
        {"usage_id": "USG-3", "tower_id": "TWR-BAD", "usage_date": "2026-11-01", "data_mb": "50.0"},
    ]
    outcome = validate_and_clean(
        entity_name="usage_records",
        raw_rows=raw,
        pk_col="usage_id",
        known_fks={"tower_id": {"TWR-1"}},
        required_cols=("tower_id", "usage_date", "data_mb"),
        non_negative_cols=("data_mb",),
        date_cols=("usage_date",),
        upper_cols=("usage_id", "tower_id"),
    )
    assert len(outcome.valid_rows) == 1
    assert outcome.valid_rows[0]["tower_id"] == "TWR-1"
    assert outcome.valid_rows[0]["usage_date"] == "2026-11-01"
    assert outcome.duplicates_removed == 1
    assert len(outcome.quarantine_rows) == 2
