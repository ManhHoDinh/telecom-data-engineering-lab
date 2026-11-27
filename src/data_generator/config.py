"""Configuration, presets, and hardware guardrails for synthetic data generation."""

from dataclasses import dataclass
from pathlib import Path
import shutil

import yaml

from src.common.config import PROJECT_ROOT


PRESETS_PATH = PROJECT_ROOT / "config" / "datasets" / "presets.yaml"


@dataclass(frozen=True)
class DefectConfig:
    """Configurable rates for intentional data-quality defects."""

    duplicate_rate: float = 0.02
    null_rate: float = 0.02
    late_arrival_rate: float = 0.03
    invalid_rate: float = 0.015
    inconsistent_format_rate: float = 0.02


@dataclass(frozen=True)
class GeneratorConfig:
    """Parameters controlling synthetic telecom dataset generation."""

    preset_name: str
    num_regions: int
    num_towers: int
    num_customers: int
    days: int
    avg_sessions_per_sub_day: float
    outage_probability: float
    incident_region: str
    defects: DefectConfig
    seed: int = 42
    start_date: str = "2026-10-01"
    schema_version: str = "v1"


class HardwareGuardrailError(RuntimeError):
    """Raised when a large dataset preset exceeds safe host disk/memory bounds."""


def load_preset_config(
    preset_name: str = "small",
    seed: int = 42,
    start_date: str = "2026-10-01",
    schema_version: str = "v1",
    presets_file: Path = PRESETS_PATH,
) -> GeneratorConfig:
    """Load a named dataset preset from YAML configuration."""
    with presets_file.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)

    presets = raw.get("presets", {})
    if preset_name not in presets:
        available = ", ".join(sorted(presets))
        raise ValueError(f"Unknown preset '{preset_name}'. Available: {available}")

    item = presets[preset_name]
    defect_raw = item.get("defects", {})
    return GeneratorConfig(
        preset_name=preset_name,
        num_regions=int(item["num_regions"]),
        num_towers=int(item["num_towers"]),
        num_customers=int(item["num_customers"]),
        days=int(item["days"]),
        avg_sessions_per_sub_day=float(item["avg_sessions_per_sub_day"]),
        outage_probability=float(item["outage_probability"]),
        incident_region=str(item.get("incident_region", "REG-HCM")),
        defects=DefectConfig(
            duplicate_rate=float(defect_raw.get("duplicate_rate", 0.0)),
            null_rate=float(defect_raw.get("null_rate", 0.0)),
            late_arrival_rate=float(defect_raw.get("late_arrival_rate", 0.0)),
            invalid_rate=float(defect_raw.get("invalid_rate", 0.0)),
            inconsistent_format_rate=float(defect_raw.get("inconsistent_format_rate", 0.0)),
        ),
        seed=seed,
        start_date=start_date,
        schema_version=schema_version,
    )


def check_hardware_guardrail(
    config: GeneratorConfig,
    output_dir: Path,
    force: bool = False,
) -> None:
    """Prevent accidental exhaustion of local disk space on large presets."""
    target = output_dir if output_dir.exists() else PROJECT_ROOT
    free_gb = shutil.disk_usage(target).free / (1024**3)
    estimated_rows = config.num_customers * config.days * config.avg_sessions_per_sub_day

    if config.preset_name == "large" and not force:
        if free_gb < 5.0:
            raise HardwareGuardrailError(
                f"Preset 'large' requires >= 5.0 GB free disk (found {free_gb:.2f} GB). "
                "Use 'small'/'medium' or pass --force if intentional."
            )
    if estimated_rows > 2_000_000 and free_gb < 3.0 and not force:
        raise HardwareGuardrailError(
            f"Estimated {int(estimated_rows):,} rows with only {free_gb:.2f} GB free disk."
        )
