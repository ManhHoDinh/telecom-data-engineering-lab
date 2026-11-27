"""CLI tool to profile raw CSV/JSONL datasets (Phase 1 Data Quality inspection)."""

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.quality.profiler import profile_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Profile CSV/JSONL files in a directory.")
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=PROJECT_ROOT / "data" / "raw" / "small",
        help="Directory containing raw CSV or JSONL files.",
    )
    args = parser.parse_args()

    files = sorted(
        list(args.input_dir.glob("*.csv")) + list(args.input_dir.glob("*.jsonl"))
    )
    if not files:
        print(f"No CSV/JSONL files found in {args.input_dir}")
        return 1

    for path in files:
        prof = profile_file(path)
        print(f"\n=== {prof.dataset_name} | rows={prof.row_count} | exact_dups={prof.duplicate_rows} ===")
        for col in prof.columns:
            print(
                f"  {col.name:<24} nulls={col.null_count:>4} ({col.null_pct:>5.2f}%) "
                f"distinct={col.distinct_count:>6} sample={col.sample_values}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
