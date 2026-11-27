"""Idempotent loader for the Phase 0 tiny telecom sample dataset."""

import csv
from dataclasses import dataclass
from pathlib import Path
import sys

import psycopg

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.common.config import SAMPLE_DATA_DIR, configure_logging, load_settings
from src.common.db import get_connection


@dataclass(frozen=True)
class TableLoadSpec:
    """Declarative mapping from CSV file to PostgreSQL upsert statement."""

    table_name: str
    csv_filename: str
    columns: tuple[str, ...]
    pk_column: str


LOAD_ORDER: tuple[TableLoadSpec, ...] = (
    TableLoadSpec(
        table_name="telecom.regions",
        csv_filename="regions.csv",
        columns=("region_id", "region_name", "area_type", "population_estimate"),
        pk_column="region_id",
    ),
    TableLoadSpec(
        table_name="telecom.cell_towers",
        csv_filename="cell_towers.csv",
        columns=("tower_id", "region_id", "technology", "capacity_mbps", "status", "installed_date"),
        pk_column="tower_id",
    ),
    TableLoadSpec(
        table_name="telecom.mobile_plans",
        csv_filename="mobile_plans.csv",
        columns=(
            "plan_id",
            "plan_name",
            "billing_type",
            "monthly_fee_vnd",
            "data_allowance_gb",
            "voice_minutes",
        ),
        pk_column="plan_id",
    ),
    TableLoadSpec(
        table_name="telecom.customers",
        csv_filename="customers.csv",
        columns=("customer_id", "region_id", "segment", "age_group", "signup_date", "status"),
        pk_column="customer_id",
    ),
    TableLoadSpec(
        table_name="telecom.subscriptions",
        csv_filename="subscriptions.csv",
        columns=(
            "subscription_id",
            "customer_id",
            "plan_id",
            "activation_date",
            "expiration_date",
            "status",
        ),
        pk_column="subscription_id",
    ),
    TableLoadSpec(
        table_name="telecom.usage_records",
        csv_filename="usage_records.csv",
        columns=(
            "usage_id",
            "subscription_id",
            "tower_id",
            "usage_date",
            "data_mb",
            "voice_minutes",
            "sms_count",
            "avg_throughput_mbps",
        ),
        pk_column="usage_id",
    ),
)


def _normalize_row(row: dict[str, str], columns: tuple[str, ...]) -> tuple[str | None, ...]:
    """Convert empty CSV strings into SQL NULL (`None`) while preserving column order."""
    return tuple(None if row[col] == "" else row[col] for col in columns)


def _build_upsert_sql(spec: TableLoadSpec) -> str:
    cols_sql = ", ".join(spec.columns)
    placeholders = ", ".join(["%s"] * len(spec.columns))
    update_cols = [c for c in spec.columns if c != spec.pk_column]
    updates_sql = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)
    return (
        f"INSERT INTO {spec.table_name} ({cols_sql}) "
        f"VALUES ({placeholders}) "
        f"ON CONFLICT ({spec.pk_column}) DO UPDATE SET {updates_sql};"
    )


def load_sample_dataset(
    conn: psycopg.Connection,
    sample_dir: Path = SAMPLE_DATA_DIR,
) -> dict[str, int]:
    """Load all sample CSVs in parent-before-child order inside a single transaction."""
    counts: dict[str, int] = {}
    with conn.transaction():
        with conn.cursor() as cur:
            for spec in LOAD_ORDER:
                csv_path = sample_dir / spec.csv_filename
                if not csv_path.exists():
                    raise FileNotFoundError(f"Missing sample CSV: {csv_path}")

                with csv_path.open("r", encoding="utf-8", newline="") as handle:
                    reader = csv.DictReader(handle)
                    rows = [_normalize_row(row, spec.columns) for row in reader]

                upsert_sql = _build_upsert_sql(spec)
                if rows:
                    cur.executemany(upsert_sql, rows)
                counts[spec.table_name] = len(rows)
    return counts


def main() -> int:
    settings = load_settings()
    logger = configure_logging(settings.log_level)
    logger.info("Loading sample dataset from %s into %s", SAMPLE_DATA_DIR, settings.postgres_db)

    try:
        with get_connection(settings) as conn:
            counts = load_sample_dataset(conn)
    except Exception:
        logger.exception("Failed to load sample dataset")
        return 1

    for table_name, row_count in counts.items():
        logger.info("Upserted %-24s : %d rows", table_name, row_count)
    logger.info("Sample dataset load completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
