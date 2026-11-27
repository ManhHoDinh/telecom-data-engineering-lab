"""CLI to build Gold Warehouse business reports and HTML dashboard."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics.reports import write_reports
from src.common.config import configure_logging, load_settings


def main() -> int:
    settings = load_settings()
    logger = configure_logging(settings.log_level)
    json_path, html_path = write_reports(settings)
    logger.info("Generated JSON report summary: %s", json_path)
    logger.info("Generated HTML BI dashboard : %s", html_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
