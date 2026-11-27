# Operations Runbook — Incident Recovery, Backfill & Disaster Recovery

## 1. Pipeline Failure Recovery

1. Inspect recent failures in `ops.pipeline_runs`:
   ```sql
   SELECT run_id, run_mode, status, started_at, error_message
   FROM ops.pipeline_runs
   ORDER BY started_at DESC
   LIMIT 10;
   ```
2. Because Bronze-to-Silver runs inside a PostgreSQL transaction per batch, a failed run leaves `silver.*` clean without partial writes. Fix the root cause (e.g., DB availability or corrupt source path) and rerun the same command safely (idempotent).

## 2. Investigating Quarantined Records

1. Inspect counts and reasons:
   ```sql
   SELECT entity_name, reason, COUNT(*)
   FROM silver.quarantine_records
   GROUP BY entity_name, reason
   ORDER BY COUNT(*) DESC;
   ```
2. Inspect local JSONL quarantine artifacts in `data/quarantine/<run_id>_<entity>.jsonl`.

## 3. Safe Date-Window Backfill

To reprocess a historical window (e.g., after fixing a late-arriving upstream file):
```powershell
uv run python scripts/utilities/run_pipeline.py --input-dir data/raw/small --mode backfill --start-date 2026-10-10 --end-date 2026-10-20
uv run dbt run --project-dir dbt --profiles-dir dbt
uv run dbt test --project-dir dbt --profiles-dir dbt
```

## 4. Disaster Recovery (Local Lab)

- **Preserve data across restarts:** `docker compose stop` / `docker compose up -d`
- **Full rebuild from scratch (DESTRUCTIVE — requires explicit confirmation):**
  1. `docker compose down -v`
  2. `docker compose up -d --wait`
  3. Re-apply `infra/postgres/02_elt_schemas.sql`, rerun `run_pipeline.py`, `dbt snapshot`, `dbt run`, `dbt test`, `export_lakehouse.py`, `generate_reports.py`, and `run_ml_pipeline.py`.
