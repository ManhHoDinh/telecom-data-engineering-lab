"""CLI to run PostgreSQL vs DuckDB vs Pandas benchmark."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics.engine_benchmark import run_engine_benchmark
from src.common.config import configure_logging, load_settings


def main() -> int:
    settings = load_settings()
    logger = configure_logging(settings.log_level)
    results = run_engine_benchmark(settings)
    for r in results:
        logger.info("%-24s | rows=%3d | elapsed=%.2f ms", r["engine"], r["rows_out"], r["elapsed_ms"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
