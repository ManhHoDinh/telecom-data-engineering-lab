# Telecom Data Intelligence Platform — Data Engineering Lab

[![CI](https://github.com/ManhHoDinh/telecom-data-engineering-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/ManhHoDinh/telecom-data-engineering-lab/actions/workflows/ci.yml)

A production-style, hardware-conscious **Telecom Data Engineering & Analytics Platform** built locally with **Python 3.13**, **PostgreSQL 16**, **dbt Core**, **DuckDB + PyArrow (Parquet)**, and **scikit-learn**, paired with a progressive 10-phase Data Engineering curriculum.

---

## Key Engineering Capabilities

- **Deterministic Synthetic Telecom Engine (`src/data_generator/`):** Models 15 interrelated telecom entities (regions, 2G/3G/4G LTE/5G technologies, cell towers, plans, customers, subscriptions, recharges, usage, network sessions/events, outages, maintenance, complaints, churn, cell KPIs) with controlled incident simulation, schema evolution (`v1` $\rightarrow$ `v2`), defect injection, and disk-space guardrails.
- **Medallion ELT with Data Contracts (`src/pipelines/`):**
  - **Bronze:** Raw `JSONB` landing (`bronze.raw_records`) preserving original payloads and schema versions.
  - **Quality Gate & Quarantine:** Normalizes formats, deduplicates by primary key, validates ranges & foreign keys, and isolates invalid records to `silver.quarantine_records` + `data/quarantine/*.jsonl`.
  - **Silver:** Idempotent `ON CONFLICT DO UPDATE` upserts, `7`-day watermark lookback for late-arriving data, exponential-backoff retries, `ops.pipeline_runs` observability, and strict reconciliation (`rows_read == rows_loaded + rows_quarantined + duplicates_removed`).
- **Dimensional Warehouse & SCD Type 2 (`dbt/`):** Kimball Star Schema (`7` dimensions, `6` facts, `1` intermediate view, `1` SCD Type 2 snapshot `snap_customers`) with `41` automated dbt data tests.
- **Lakehouse & Engine Benchmarking (`src/lakehouse/`, `src/analytics/`):** Exports curated Parquet files queried via DuckDB and benchmarks **PostgreSQL vs DuckDB vs Pandas** alongside a broadcast-join PySpark job (`spark/jobs/`).
- **Business Reporting & Incident RCA (`src/analytics/reports.py`):** Generates Executive, Network Performance, Customer Experience, Revenue, and Incident Root Cause Analysis reports (`dashboards/telecom_executive_dashboard.html`).
- **Reproducible ML (`ml/`):** Leakage-free feature engineering from Gold/Silver tables for customer segmentation (K-Means/Hierarchical/DBSCAN/PCA), Random Forest churn & cell congestion risk classifiers, and traffic forecasting (7-day moving average baseline vs Random Forest), persisting predictions back to `ml.*`.

---

## Architecture

```mermaid
flowchart TB
    subgraph SRC["🔧 Data Generation"]
        GEN["Synthetic Telecom Generator\n15 Entities • Seed 42\nSchema v1→v2 • Defect Injection"]
    end

    subgraph BRONZE["🥉 Bronze Layer"]
        RAW["bronze.raw_records\nJSONB Payloads"]
    end

    subgraph QUALITY["🛡️ Quality Gate"]
        PROF["Profiler → Normalizer → Dedup → FK Validator"]
    end

    subgraph QUARANTINE["⚠️ Quarantine"]
        QUAR["silver.quarantine_records + JSONL"]
    end

    subgraph SILVER["🥈 Silver Layer"]
        SIL["15 Clean Tables\nIdempotent UPSERT\nops.watermarks"]
    end

    subgraph GOLD["🥇 Gold — dbt Star Schema"]
        DIM["7 Dimensions\ndate • region • tech • cell\nplan • customer • subscription"]
        FACTS["6 Facts + SCD2 Snapshot\nusage • recharge • events\nperformance • complaints"]
    end

    subgraph CONSUME["📊 Consumption"]
        LAKE["Parquet Lakehouse\nDuckDB OLAP"]
        BI["BI Dashboard & RCA\nHTML + JSON"]
        ML_OUT["ML Pipeline\nClustering • Churn RF\nCongestion RF • Forecast"]
    end

    GEN --> RAW --> PROF
    PROF -->|"❌ Invalid"| QUAR
    PROF -->|"✅ Valid"| SIL
    SIL --> DIM & FACTS
    FACTS --> LAKE & BI & ML_OUT
    SIL -->|"Features"| ML_OUT

    style SRC fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style BRONZE fill:#fff3e0,stroke:#e65100,stroke-width:2px
    style QUALITY fill:#fce4ec,stroke:#c62828,stroke-width:2px
    style QUARANTINE fill:#fff9c4,stroke:#f57f17,stroke-width:2px
    style SILVER fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style GOLD fill:#fff8e1,stroke:#ff8f00,stroke-width:2px
    style CONSUME fill:#ede7f6,stroke:#4527a0,stroke-width:2px
```

> 📐 Full architecture diagrams (ERD, pipeline flow, infrastructure stack, ML pipeline, curriculum): [docs/architecture/architecture_overview.md](docs/architecture/architecture_overview.md)

---

## Verified Local Metrics & Benchmarks

Measured locally on Windows 11 Pro (4 cores / 8 threads, `small` preset: 500 customers, 45 days, 51,655 sessions):

- **ELT Reconciliation:** `read=78,806` $\rightarrow$ `loaded=78,064`, `quarantined=311`, `duplicates=431` (`100%` accounted).
- **dbt Build & Tests:** `21/21` models (`0` warnings), `1/1` SCD2 snapshot, `41/41` data tests passing.
- **Automated Test Suite (`pytest`):** `15/15` unit, integration, warehouse contract, and Spark syntax tests passing.
- **Engine Benchmark (51,655 sessions join + aggregation):**
  - DuckDB (Parquet): `30.56 ms`
  - PostgreSQL 16 (Docker): `36.61 ms`
  - Pandas (Parquet): `537.90 ms`
- **ML Evaluation:** Churn Random Forest ROC-AUC `0.9567` (test) / `0.9787` (5-fold CV); Congestion RF F1 `0.3764`; Traffic Forecast MAE `31.50 GB` (7-day MA baseline) vs `36.52 GB` (RF).

---

## Prerequisites

- **Docker Desktop** (running WSL2 backend)
- **Python 3.11–3.13** (`3.13.1` verified) and [`uv`](https://docs.astral.sh/uv/) (or `pip`)
- **Git 2.35+**

---

## Quick Start

### 1. Configure Environment & Start PostgreSQL

```powershell
Copy-Item .env.example .env   # Create local config (ignored by Git)
docker compose up -d --wait
```

> **Note:** On fresh database creation, `docker-compose.yml` mounts both `infra/postgres/init.sql` and `infra/postgres/02_elt_schemas.sql` automatically. If you already had an existing `telecom_pg_data` volume from Phase 0, apply the ELT schemas once:
> ```powershell
> Get-Content infra/postgres/02_elt_schemas.sql | docker compose exec -T postgres psql -U telecom_de -d telecom_lab
> ```

### 2. Install Python Dependencies

```powershell
uv sync --python 3.13
```

### 3. Generate Data & Run End-to-End Pipeline

```powershell
# Generate deterministic synthetic telecom data (presets: tiny, small, medium, large)
uv run python scripts/utilities/generate_data.py --preset small --seed 42

# Profile raw files (nulls, duplicates, distinct counts)
uv run python scripts/utilities/profile_data.py --input-dir data/raw/small

# Run Bronze -> Quality Gate -> Silver ELT pipeline
uv run python scripts/utilities/run_pipeline.py --input-dir data/raw/small --mode full
```

### 4. Build Data Warehouse (`dbt`), Export Parquet & Run Analytics/ML

```powershell
uv run dbt snapshot --project-dir dbt --profiles-dir dbt
uv run dbt run --project-dir dbt --profiles-dir dbt
uv run dbt test --project-dir dbt --profiles-dir dbt

uv run python scripts/utilities/export_lakehouse.py
uv run python scripts/utilities/generate_reports.py
uv run python scripts/utilities/run_benchmark.py
uv run python scripts/utilities/run_ml_pipeline.py
```

Open `dashboards/telecom_executive_dashboard.html` in any browser to inspect the Executive, Network Performance, Customer Experience, Revenue, and Incident RCA reports.

### 5. Validate Environment & Run Full Test Suite

```powershell
uv run python scripts/validation/validate_env.py
uv run pytest -v tests spark/tests
```

---

## Optional Heavy Infrastructure Profiles

To respect local RAM and disk budgets, optional services (`MinIO`, `Metabase`, `Kafka`, `Apache Spark`) live in [infra/optional-stack.compose.yml](infra/optional-stack.compose.yml) behind explicit `--profile` flags:

```powershell
# Example: start Metabase BI on http://127.0.0.1:3000
docker compose -f docker-compose.yml -f infra/optional-stack.compose.yml --profile metabase up -d
```

See [ADR-002](docs/architecture/architecture_decisions/ADR-002-local-infra-tradeoffs.md) for resource sizing and scaling trade-offs.

---

## Stop, Inspect & Reset

- **Interactive SQL (`psql` inside Docker):**
  ```powershell
  docker compose exec postgres psql -U telecom_de -d telecom_lab
  ```
- **Stop services (preserves `telecom_pg_data` volume):**
  ```powershell
  docker compose stop
  ```
- **Remove containers (preserves `telecom_pg_data` volume):**
  ```powershell
  docker compose down
  ```
- **Destructive full reset (WARNING — deletes all database data):**
  ```powershell
  docker compose down -v
  ```

---

## Repository Structure

```text
telecom-data-engineering-lab/
├── .github/workflows/ci.yml        # End-to-end CI (generate → ELT → dbt → export → ML → pytest)
├── config/                         # Dataset presets & configurable KPI/SLO thresholds
├── dags/                           # Airflow daily orchestration DAG blueprint
├── dashboards/                     # Metabase query pack & generated HTML/JSON reports
├── data/                           # Sample CSVs + gitignored raw/processed/quarantine data
├── dbt/                            # dbt Core project (staging, intermediate, marts, snapshots, tests)
├── docs/                           # Curriculum roadmap, lessons (00-10), ADRs, data dictionary, runbooks
├── exercises/                      # Hands-on learning tasks per phase
├── infra/                          # Docker Compose optional profiles & PostgreSQL DDL scripts
├── ml/                             # Feature engineering, clustering, Random Forest, forecasting
├── scripts/                        # Setup, validation, and pipeline CLI entrypoints
├── spark/                          # PySpark broadcast-join KPI aggregation job & syntax test
├── sql/                            # Progressive SQL exercises & separated reference solutions
├── src/                            # Core Python modules (generator, ingestion, quality, ELT, lakehouse, analytics)
└── tests/                          # Unit, integration, and warehouse data-quality tests
```

---

## Curriculum & Documentation

- **Curriculum Roadmap:** [docs/roadmap.md](docs/roadmap.md)
- **Progress Tracker:** [docs/learning_progress.md](docs/learning_progress.md)
- **Lessons 00–10:** [Lesson 00](docs/lessons/lesson_00_environment_and_data_foundations.md) · [Lessons 01–05](docs/lessons/lesson_01_to_05_foundations_to_infra.md) · [Lessons 06–10](docs/lessons/lesson_06_to_10_warehouse_to_senior.md)
- **Data Dictionary & KPIs:** [Full Warehouse Dictionary](docs/data_dictionary/full_warehouse_dictionary.md) · [Metric Definitions](docs/business/metric_definitions.md) · [Business Requirements](docs/business/business_requirements.md)
- **Architecture & Operations:** [Architecture Overview](docs/architecture/architecture_overview.md) · [ADRs](docs/architecture/architecture_decisions/) · [Incident & Backfill Runbook](docs/runbooks/incident_and_backfill_runbook.md)

---

## Troubleshooting

- **Slow PostgreSQL connections (~130s delay on Windows):** Ensure `POSTGRES_HOST=127.0.0.1` (not `localhost`) in `.env` to avoid IPv6 `::1` fallback timeouts. See [windows_docker_networking.md](docs/troubleshooting/windows_docker_networking.md).
- **Docker daemon unavailable:** Verify Docker Desktop is running (`wsl -l -v` shows `docker-desktop Running`).
- **Large dataset blocked:** Preset `large` requires $\ge 5\text{ GB}$ free disk space by default; use `small` or `medium` for local development.
