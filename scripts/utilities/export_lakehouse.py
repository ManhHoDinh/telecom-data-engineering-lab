"""CLI to export Gold/Silver warehouse tables to Parquet and run a DuckDB verification query."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.common.config import configure_logging, load_settings
from src.lakehouse.parquet_exporter import export_tables_to_parquet, query_lakehouse_kpis


def main() -> int:
    settings = load_settings()
    logger = configure_logging(settings.log_level)
    exported = export_tables_to_parquet(settings)
    logger.info("Exported %d Parquet tables to data/processed/lakehouse", len(exported))
    sample = query_lakehouse_kpis()
    logger.info("DuckDB Parquet verification returned %d region-technology KPI rows", len(sample))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
