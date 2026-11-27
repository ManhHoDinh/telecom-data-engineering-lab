# Telecom Data Engineering Lab

A progressive, end-to-end Data Engineering apprenticeship platform built around a synthetic **Telecom Data Intelligence Platform** (Phases 0–10).

## Architecture Overview

```
Synthetic Telecom Generator (CSV + JSONL, deterministic seed, defect injection)
   │
   ▼  Phase 4 ELT (Bronze JSONB -> Quality Gate / Quarantine -> Silver Upsert + Watermarks)
PostgreSQL 16 (Docker, 512m limit)
   │
   ├──► Phase 6 dbt Core (Kimball Star Schema in `gold.*` + SCD2 `snap_customers` + 41 dbt tests)
   │       │
   │       ├──► Phase 5/8 Parquet Lakehouse + DuckDB OLAP & Engine Benchmark
   │       ├──► Phase 7 Executive, Network, Experience, Revenue & Incident RCA Dashboard (HTML/JSON)
   │       └──► Phase 9 Reproducible ML (K-Means/PCA, Random Forest Churn/Congestion, Forecasting)
```

## Technologies Used

- **Core Always-On Stack:** Python `3.13.1`, `uv`, Docker + Docker Compose, PostgreSQL `16.6-bookworm`, `psycopg`, `dbt-postgres`, `duckdb`, `pyarrow`, `pandas`, `scikit-learn`, `pytest`.
- **Optional Profiled Stack (`infra/optional-stack.compose.yml`):** MinIO, Metabase, Apache Spark, Kafka, plus Airflow DAG blueprint (`dags/telecom_daily_elt_dag.py`).

## Prerequisites

- Windows 11 Pro (x64) with Docker Desktop (WSL2 running)
- Python 3.11–3.13 and `uv`
- Git

## Quick Start & End-to-End Execution

### 1. Start PostgreSQL & Sync Python Environment

```powershell
Copy-Item .env.example .env   # if .env does not exist
docker compose up -d --wait
uv sync --python 3.13
```

### 2. Apply ELT Schemas (only needed if `pg_data` already existed prior to Phase 4)

```powershell
Get-Content infra/postgres/02_elt_schemas.sql | docker compose exec -T postgres psql -U telecom_de -d telecom_lab
```

### 3. Generate Data & Run ELT Pipeline (Phases 3–4)

```powershell
uv run python scripts/utilities/generate_data.py --preset small --seed 42
uv run python scripts/utilities/profile_data.py --input-dir data/raw/small
uv run python scripts/utilities/run_pipeline.py --input-dir data/raw/small --mode full
```

### 4. Build Warehouse Models & Parquet Lakehouse (Phases 5–6)

```powershell
uv run dbt snapshot --project-dir dbt --profiles-dir dbt
uv run dbt run --project-dir dbt --profiles-dir dbt
uv run dbt test --project-dir dbt --profiles-dir dbt
uv run python scripts/utilities/export_lakehouse.py
```

### 5. Generate BI Reports, Run Benchmark & ML Pipelines (Phases 7–9)

```powershell
uv run python scripts/utilities/generate_reports.py
uv run python scripts/utilities/run_benchmark.py
uv run python scripts/utilities/run_ml_pipeline.py
```

View the interactive BI report at `dashboards/telecom_executive_dashboard.html`.

### 6. Run Validation & Automated Tests

```powershell
uv run python scripts/validation/validate_env.py
uv run pytest -v
```

### 7. Interactive SQL (`psql` via Docker)

```powershell
docker compose exec postgres psql -U telecom_de -d telecom_lab
```

## Stop & Reset Commands

- **Stop database (preserves data):** `docker compose stop`
- **Stop & remove container (preserves volume):** `docker compose down`
- **Full destructive reset (WARNING: wipes `telecom_pg_data`):** `docker compose down -v`

## Troubleshooting

- **Slow PostgreSQL connection (~130s delay on Windows):** Ensure `POSTGRES_HOST=127.0.0.1` in `.env` rather than `localhost` to avoid IPv6 `::1` fallback timeouts.
- **Docker daemon not ready:** Ensure Docker Desktop is running (`wsl -l -v` shows `docker-desktop Running`).
- **Large dataset blocked:** Preset `large` triggers a hardware guardrail if free disk < 5 GB; use `small` or `medium` for local study.
