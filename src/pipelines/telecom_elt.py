"""Production-style Bronze -> Silver ELT pipeline with watermarks, quarantine, retry, and reconciliation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import logging
from pathlib import Path
import time
from typing import Any, Callable
import uuid

import psycopg

from src.common.config import Settings
from src.common.db import get_connection
from src.ingestion.bronze_loader import persist_to_bronze, read_source_records
from src.quality.validator import validate_and_clean
from src.transformations.silver_loader import persist_quarantine, upsert_silver_rows


@dataclass(frozen=True)
class EntityContract:
    """Declarative specification for ingesting, validating, and loading one telecom entity."""

    entity_name: str
    filename: str
    silver_table: str
    pk_col: str
    columns: tuple[str, ...]
    required_cols: tuple[str, ...] = ()
    non_negative_cols: tuple[str, ...] = ()
    date_cols: tuple[str, ...] = ()
    ts_cols: tuple[str, ...] = ()
    upper_cols: tuple[str, ...] = ()
    watermark_date_col: str | None = None
    fk_parents: tuple[tuple[str, str], ...] = ()  # (fk_col, parent_entity_name)


ENTITY_CONTRACTS: tuple[EntityContract, ...] = (
    EntityContract(
        entity_name="regions",
        filename="regions.csv",
        silver_table="silver.regions",
        pk_col="region_id",
        columns=("region_id", "region_name", "area_type", "population_estimate"),
        required_cols=("region_name", "area_type"),
        non_negative_cols=("population_estimate",),
        upper_cols=("region_id",),
    ),
    EntityContract(
        entity_name="network_technologies",
        filename="network_technologies.csv",
        silver_table="silver.network_technologies",
        pk_col="tech_code",
        columns=(
            "tech_code",
            "standard_name",
            "theoretical_max_mbps",
            "base_latency_ms",
            "nominal_capacity_mbps",
        ),
        required_cols=("standard_name",),
        non_negative_cols=("theoretical_max_mbps", "base_latency_ms", "nominal_capacity_mbps"),
    ),
    EntityContract(
        entity_name="cell_towers",
        filename="cell_towers.csv",
        silver_table="silver.cell_towers",
        pk_col="tower_id",
        columns=("tower_id", "region_id", "technology", "capacity_mbps", "status", "installed_date"),
        required_cols=("region_id", "technology", "status"),
        non_negative_cols=("capacity_mbps",),
        date_cols=("installed_date",),
        upper_cols=("tower_id", "region_id", "status"),
        fk_parents=(("region_id", "regions"), ("technology", "network_technologies")),
    ),
    EntityContract(
        entity_name="mobile_plans",
        filename="mobile_plans.csv",
        silver_table="silver.mobile_plans",
        pk_col="plan_id",
        columns=(
            "plan_id",
            "plan_name",
            "billing_type",
            "monthly_fee_vnd",
            "data_allowance_gb",
            "voice_minutes",
        ),
        required_cols=("plan_name", "billing_type"),
        non_negative_cols=("monthly_fee_vnd", "data_allowance_gb", "voice_minutes"),
        upper_cols=("plan_id", "billing_type"),
    ),
    EntityContract(
        entity_name="customers",
        filename="customers.csv",
        silver_table="silver.customers",
        pk_col="customer_id",
        columns=("customer_id", "region_id", "segment", "age_group", "signup_date", "status"),
        required_cols=("region_id", "segment", "signup_date", "status"),
        date_cols=("signup_date",),
        upper_cols=("customer_id", "region_id", "segment", "status"),
        fk_parents=(("region_id", "regions"),),
    ),
    EntityContract(
        entity_name="subscriptions",
        filename="subscriptions.csv",
        silver_table="silver.subscriptions",
        pk_col="subscription_id",
        columns=(
            "subscription_id",
            "customer_id",
            "plan_id",
            "activation_date",
            "expiration_date",
            "status",
        ),
        required_cols=("customer_id", "plan_id", "activation_date", "status"),
        date_cols=("activation_date", "expiration_date"),
        upper_cols=("subscription_id", "customer_id", "plan_id", "status"),
        fk_parents=(("customer_id", "customers"), ("plan_id", "mobile_plans")),
    ),
    EntityContract(
        entity_name="network_maintenance",
        filename="network_maintenance.csv",
        silver_table="silver.network_maintenance",
        pk_col="maintenance_id",
        columns=(
            "maintenance_id",
            "tower_id",
            "maintenance_date",
            "start_hour",
            "duration_minutes",
            "reason",
        ),
        required_cols=("tower_id", "maintenance_date", "reason"),
        non_negative_cols=("start_hour", "duration_minutes"),
        date_cols=("maintenance_date",),
        upper_cols=("maintenance_id", "tower_id"),
        watermark_date_col="maintenance_date",
        fk_parents=(("tower_id", "cell_towers"),),
    ),
    EntityContract(
        entity_name="network_outages",
        filename="network_outages.csv",
        silver_table="silver.network_outages",
        pk_col="outage_id",
        columns=(
            "outage_id",
            "tower_id",
            "region_id",
            "outage_date",
            "start_hour",
            "duration_minutes",
            "root_cause",
            "severity",
        ),
        required_cols=("tower_id", "region_id", "outage_date", "root_cause", "severity"),
        non_negative_cols=("start_hour", "duration_minutes"),
        date_cols=("outage_date",),
        upper_cols=("outage_id", "tower_id", "region_id", "severity"),
        watermark_date_col="outage_date",
        fk_parents=(("tower_id", "cell_towers"), ("region_id", "regions")),
    ),
    EntityContract(
        entity_name="network_performance_metrics",
        filename="network_performance_metrics.csv",
        silver_table="silver.network_performance_metrics",
        pk_col="metric_id",
        columns=(
            "metric_id",
            "tower_id",
            "region_id",
            "metric_date",
            "technology",
            "availability_pct",
            "accessibility_pct",
            "drop_rate_pct",
            "avg_throughput_mbps",
            "p95_latency_ms",
            "congestion_pct",
        ),
        required_cols=("tower_id", "region_id", "metric_date", "technology"),
        non_negative_cols=(
            "availability_pct",
            "accessibility_pct",
            "drop_rate_pct",
            "avg_throughput_mbps",
            "p95_latency_ms",
            "congestion_pct",
        ),
        date_cols=("metric_date",),
        upper_cols=("metric_id", "tower_id", "region_id"),
        watermark_date_col="metric_date",
        fk_parents=(("tower_id", "cell_towers"), ("region_id", "regions")),
    ),
    EntityContract(
        entity_name="usage_records",
        filename="usage_records.csv",
        silver_table="silver.usage_records",
        pk_col="usage_id",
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
        required_cols=("subscription_id", "tower_id", "usage_date", "data_mb"),
        non_negative_cols=("data_mb", "voice_minutes", "sms_count", "avg_throughput_mbps"),
        date_cols=("usage_date",),
        upper_cols=("usage_id", "subscription_id", "tower_id"),
        watermark_date_col="usage_date",
        fk_parents=(("subscription_id", "subscriptions"), ("tower_id", "cell_towers")),
    ),
    EntityContract(
        entity_name="recharge_transactions",
        filename="recharge_transactions.csv",
        silver_table="silver.recharge_transactions",
        pk_col="recharge_id",
        columns=(
            "recharge_id",
            "subscription_id",
            "customer_id",
            "recharge_date",
            "amount_vnd",
            "channel",
        ),
        required_cols=("subscription_id", "customer_id", "recharge_date", "amount_vnd"),
        non_negative_cols=("amount_vnd",),
        date_cols=("recharge_date",),
        upper_cols=("recharge_id", "subscription_id", "customer_id", "channel"),
        watermark_date_col="recharge_date",
        fk_parents=(("subscription_id", "subscriptions"), ("customer_id", "customers")),
    ),
    EntityContract(
        entity_name="complaints",
        filename="complaints.csv",
        silver_table="silver.complaints",
        pk_col="complaint_id",
        columns=(
            "complaint_id",
            "customer_id",
            "subscription_id",
            "tower_id",
            "complaint_date",
            "category",
            "resolution_status",
        ),
        required_cols=("customer_id", "subscription_id", "tower_id", "complaint_date", "category"),
        date_cols=("complaint_date",),
        upper_cols=("complaint_id", "customer_id", "subscription_id", "tower_id"),
        watermark_date_col="complaint_date",
        fk_parents=(
            ("customer_id", "customers"),
            ("subscription_id", "subscriptions"),
            ("tower_id", "cell_towers"),
        ),
    ),
    EntityContract(
        entity_name="churn_events",
        filename="churn_events.csv",
        silver_table="silver.churn_events",
        pk_col="churn_id",
        columns=("churn_id", "customer_id", "subscription_id", "churn_date", "churn_reason"),
        required_cols=("customer_id", "subscription_id", "churn_date", "churn_reason"),
        date_cols=("churn_date",),
        upper_cols=("churn_id", "customer_id", "subscription_id"),
        watermark_date_col="churn_date",
        fk_parents=(("customer_id", "customers"), ("subscription_id", "subscriptions")),
    ),
    EntityContract(
        entity_name="network_sessions",
        filename="network_sessions.jsonl",
        silver_table="silver.network_sessions",
        pk_col="session_id",
        columns=(
            "session_id",
            "subscription_id",
            "tower_id",
            "session_timestamp",
            "duration_sec",
            "data_mb",
            "throughput_mbps",
            "dropped",
            "schema_version",
        ),
        required_cols=("subscription_id", "tower_id", "session_timestamp", "data_mb"),
        non_negative_cols=("duration_sec", "data_mb", "throughput_mbps"),
        ts_cols=("session_timestamp",),
        upper_cols=("session_id", "subscription_id", "tower_id"),
        watermark_date_col="session_timestamp",
        fk_parents=(("subscription_id", "subscriptions"), ("tower_id", "cell_towers")),
    ),
    EntityContract(
        entity_name="network_events",
        filename="network_events.jsonl",
        silver_table="silver.network_events",
        pk_col="event_id",
        columns=(
            "event_id",
            "tower_id",
            "subscription_id",
            "event_type",
            "severity",
            "event_timestamp",
            "schema_version",
            "firmware_version",
            "signal_rsrp_dbm",
        ),
        required_cols=("tower_id", "event_type", "severity", "event_timestamp"),
        ts_cols=("event_timestamp",),
        upper_cols=("event_id", "tower_id", "subscription_id"),
        watermark_date_col="event_timestamp",
        fk_parents=(("tower_id", "cell_towers"),),
    ),
)


@dataclass
class PipelineSummary:
    run_id: str
    status: str
    rows_read: int
    rows_loaded: int
    rows_quarantined: int
    duplicates_removed: int
    entity_metrics: dict[str, dict[str, int]]


def _run_with_retry(
    fn: Callable[[], Any],
    logger: logging.Logger,
    max_attempts: int = 3,
    base_delay_sec: float = 0.5,
) -> Any:
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except psycopg.OperationalError as exc:
            if attempt == max_attempts:
                raise
            delay = base_delay_sec * (2 ** (attempt - 1))
            logger.warning(
                "Transient DB error (attempt %d/%d): %s. Retrying in %.1fs...",
                attempt,
                max_attempts,
                exc,
                delay,
            )
            time.sleep(delay)


def _extract_row_date(row: dict[str, Any], col: str) -> date | None:
    raw = row.get(col)
    if not raw:
        return None
    s = str(raw).strip().replace("/", "-")
    return date.fromisoformat(s[:10])


def _filter_by_window(
    rows: list[dict[str, Any]],
    date_col: str | None,
    min_date: date | None,
    max_date: date | None,
) -> list[dict[str, Any]]:
    if not date_col or (min_date is None and max_date is None):
        return rows
    filtered: list[dict[str, Any]] = []
    for row in rows:
        try:
            d = _extract_row_date(row, date_col)
        except ValueError:
            # Keep malformed date rows so the quality gate quarantines them visibly
            filtered.append(row)
            continue
        if d is None:
            filtered.append(row)
            continue
        if min_date is not None and d < min_date:
            continue
        if max_date is not None and d > max_date:
            continue
        filtered.append(row)
    return filtered


def _load_existing_pks(conn: psycopg.Connection, table_name: str, pk_col: str) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(f"SELECT {pk_col} FROM {table_name};")
        return {str(r[pk_col]) for r in cur.fetchall()}


def _get_watermark(conn: psycopg.Connection, entity_name: str) -> date | None:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT last_watermark_date FROM ops.pipeline_watermarks WHERE entity_name = %s;",
            (entity_name,),
        )
        row = cur.fetchone()
        return row["last_watermark_date"] if row else None


def _upsert_watermark(conn: psycopg.Connection, entity_name: str, wm_date: date) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO ops.pipeline_watermarks (entity_name, last_watermark_date, updated_at)
            VALUES (%s, %s, NOW())
            ON CONFLICT (entity_name) DO UPDATE
            SET last_watermark_date = GREATEST(
                    ops.pipeline_watermarks.last_watermark_date,
                    EXCLUDED.last_watermark_date
                ),
                updated_at = NOW();
            """,
            (entity_name, wm_date),
        )


def run_telecom_elt(
    settings: Settings,
    input_dir: Path,
    mode: str = "full",
    start_date: date | None = None,
    end_date: date | None = None,
    late_lookback_days: int = 7,
    logger: logging.Logger | None = None,
) -> PipelineSummary:
    """Execute Bronze ingestion, Quality Gate, Silver upsert, Quarantine, and Reconciliation."""
    log = logger or logging.getLogger("telecom_lab.elt")
    if mode not in ("full", "incremental", "backfill"):
        raise ValueError(f"Invalid mode '{mode}'. Choose full, incremental, or backfill.")
    if mode == "backfill" and (start_date is None or end_date is None):
        raise ValueError("Backfill mode requires both start_date and end_date.")

    run_id = f"run_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"
    started_at = datetime.now(timezone.utc)

    with get_connection(settings, autocommit=True) as ops_conn:
        with ops_conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO ops.pipeline_runs
                    (run_id, pipeline_name, run_mode, source_dir, started_at, status)
                VALUES (%s, %s, %s, %s, %s, 'RUNNING');
                """,
                (run_id, "telecom_bronze_to_silver", mode, str(input_dir), started_at),
            )

    total_read = 0
    total_loaded = 0
    total_quarantined = 0
    total_dups = 0
    entity_metrics: dict[str, dict[str, int]] = {}
    valid_pk_cache: dict[str, set[str]] = {}

    def _execute() -> None:
        nonlocal total_read, total_loaded, total_quarantined, total_dups
        with get_connection(settings) as conn:
            with conn.transaction():
                for contract in ENTITY_CONTRACTS:
                    src_path = input_dir / contract.filename
                    if not src_path.exists():
                        log.warning("Skipping missing source file: %s", src_path)
                        continue

                    raw_rows = read_source_records(src_path)

                    min_d = start_date
                    max_d = end_date
                    if mode == "incremental" and contract.watermark_date_col:
                        last_wm = _get_watermark(conn, contract.entity_name)
                        if last_wm is not None:
                            min_d = last_wm - timedelta(days=late_lookback_days)

                    scoped_rows = _filter_by_window(
                        raw_rows, contract.watermark_date_col, min_d, max_d
                    )

                    # Bronze raw persistence (append audit snapshot)
                    persist_to_bronze(
                        conn=conn,
                        run_id=run_id,
                        entity_name=contract.entity_name,
                        source_file=src_path,
                        pk_col=contract.pk_col,
                        rows=scoped_rows,
                    )

                    # Resolve valid parent primary keys for FK validation
                    known_fks: dict[str, set[str]] = {}
                    for fk_col, parent_entity in contract.fk_parents:
                        if parent_entity not in valid_pk_cache:
                            parent_contract = next(
                                c for c in ENTITY_CONTRACTS if c.entity_name == parent_entity
                            )
                            valid_pk_cache[parent_entity] = _load_existing_pks(
                                conn, parent_contract.silver_table, parent_contract.pk_col
                            )
                        known_fks[fk_col] = valid_pk_cache[parent_entity]

                    outcome = validate_and_clean(
                        entity_name=contract.entity_name,
                        raw_rows=scoped_rows,
                        pk_col=contract.pk_col,
                        known_fks=known_fks,
                        required_cols=contract.required_cols,
                        non_negative_cols=contract.non_negative_cols,
                        date_cols=contract.date_cols,
                        ts_cols=contract.ts_cols,
                        upper_cols=contract.upper_cols,
                    )

                    # Reconciliation assertion: no record silently lost
                    accounted = (
                        len(outcome.valid_rows)
                        + len(outcome.quarantine_rows)
                        + outcome.duplicates_removed
                    )
                    if accounted != len(scoped_rows):
                        raise AssertionError(
                            f"Reconciliation mismatch on {contract.entity_name}: "
                            f"read={len(scoped_rows)} vs accounted={accounted}"
                        )

                    loaded = upsert_silver_rows(
                        conn=conn,
                        table_name=contract.silver_table,
                        columns=contract.columns,
                        pk_col=contract.pk_col,
                        rows=outcome.valid_rows,
                    )
                    quarantined = persist_quarantine(
                        conn=conn,
                        run_id=run_id,
                        entity_name=contract.entity_name,
                        quarantine_rows=outcome.quarantine_rows,
                    )

                    # Cache valid PKs (existing + newly loaded) for downstream child FKs
                    existing = _load_existing_pks(conn, contract.silver_table, contract.pk_col)
                    valid_pk_cache[contract.entity_name] = existing

                    if contract.watermark_date_col and outcome.valid_rows:
                        dates = [
                            d
                            for r in outcome.valid_rows
                            if (d := _extract_row_date(r, contract.watermark_date_col)) is not None
                        ]
                        if dates:
                            _upsert_watermark(conn, contract.entity_name, max(dates))

                    total_read += len(scoped_rows)
                    total_loaded += loaded
                    total_quarantined += quarantined
                    total_dups += outcome.duplicates_removed
                    entity_metrics[contract.entity_name] = {
                        "read": len(scoped_rows),
                        "loaded": loaded,
                        "quarantined": quarantined,
                        "duplicates_removed": outcome.duplicates_removed,
                    }
                    log.info(
                        "Entity %-28s | read=%5d loaded=%5d quarantined=%3d dups=%3d",
                        contract.entity_name,
                        len(scoped_rows),
                        loaded,
                        quarantined,
                        outcome.duplicates_removed,
                    )

    try:
        _run_with_retry(_execute, log)
    except Exception as exc:
        with get_connection(settings, autocommit=True) as ops_conn:
            with ops_conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE ops.pipeline_runs
                    SET status = 'FAILED', finished_at = %s, error_message = %s
                    WHERE run_id = %s;
                    """,
                    (datetime.now(timezone.utc), str(exc), run_id),
                )
        raise

    with get_connection(settings, autocommit=True) as ops_conn:
        with ops_conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ops.pipeline_runs
                SET status = 'SUCCEEDED',
                    finished_at = %s,
                    rows_read = %s,
                    rows_loaded = %s,
                    rows_quarantined = %s,
                    duplicates_removed = %s
                WHERE run_id = %s;
                """,
                (
                    datetime.now(timezone.utc),
                    total_read,
                    total_loaded,
                    total_quarantined,
                    total_dups,
                    run_id,
                ),
            )

    return PipelineSummary(
        run_id=run_id,
        status="SUCCEEDED",
        rows_read=total_read,
        rows_loaded=total_loaded,
        rows_quarantined=total_quarantined,
        duplicates_removed=total_dups,
        entity_metrics=entity_metrics,
    )
