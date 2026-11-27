"""CLI runner for the Phase 4 Bronze -> Silver ELT pipeline."""

import argparse
from datetime import date
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.common.config import configure_logging, load_settings
from src.pipelines.telecom_elt import run_telecom_elt


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Bronze -> Silver Telecom ELT pipeline.")
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=PROJECT_ROOT / "data" / "raw" / "small",
        help="Directory containing raw telecom CSV and JSONL files.",
    )
    parser.add_argument(
        "--mode",
        choices=["full", "incremental", "backfill"],
        default="full",
        help="Execution mode (default: full).",
    )
    parser.add_argument("--start-date", type=date.fromisoformat, default=None)
    parser.add_argument("--end-date", type=date.fromisoformat, default=None)
    return parser.parse_args()


def main() -> int:
    settings = load_settings()
    logger = configure_logging(settings.log_level)
    args = parse_args()

    summary = run_telecom_elt(
        settings=settings,
        input_dir=args.input_dir,
        mode=args.mode,
        start_date=args.start_date,
        end_date=args.end_date,
        logger=logger,
    )
    logger.info(
        "Pipeline %s finished (%s): read=%d, loaded=%d, quarantined=%d, duplicates=%d",
        summary.run_id,
        summary.status,
        summary.rows_read,
        summary.rows_loaded,
        summary.rows_quarantined,
        summary.duplicates_removed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
