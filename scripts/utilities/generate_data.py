"""CLI entrypoint to generate deterministic synthetic telecom datasets."""

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.common.config import configure_logging
from src.data_generator.config import HardwareGuardrailError, load_preset_config
from src.data_generator.generator import generate_telecom_dataset


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic telecom datasets.")
    parser.add_argument(
        "--preset",
        choices=["tiny", "small", "medium", "large"],
        default="small",
        help="Dataset size preset (default: small).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic random seed.")
    parser.add_argument("--start-date", default="2026-10-01", help="Start date (YYYY-MM-DD).")
    parser.add_argument("--days", type=int, default=None, help="Override number of days.")
    parser.add_argument(
        "--schema-version",
        choices=["v1", "v2"],
        default="v1",
        help="Event schema version for schema evolution simulation.",
    )
    parser.add_argument(
        "--no-defects",
        action="store_true",
        help="Disable intentional data quality defects.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional custom output directory (defaults to data/raw/<preset>).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Bypass hardware guardrail warning for large datasets.",
    )
    return parser.parse_args()


def main() -> int:
    logger = configure_logging("INFO")
    args = parse_args()
    cfg = load_preset_config(
        preset_name=args.preset,
        seed=args.seed,
        start_date=args.start_date,
        schema_version=args.schema_version,
    )
    if args.days is not None:
        cfg = type(cfg)(
            **{
                **cfg.__dict__,
                "days": args.days,
            }
        )

    try:
        summary = generate_telecom_dataset(
            config=cfg,
            output_dir=args.output_dir,
            inject_defects=not args.no_defects,
            force=args.force,
        )
    except HardwareGuardrailError as exc:
        logger.error("Hardware guardrail blocked generation: %s", exc)
        return 2

    logger.info("Generated preset '%s' in %s", summary.preset, summary.output_dir)
    for entity, count in summary.entity_counts.items():
        logger.info("  %-28s : %d", entity, count)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
