# Telecom Data Engineering Lab

A progressive, hands-on Data Engineering learning lab built around a synthetic **Telecom Data Intelligence Platform**.

## Purpose

This repository is a long-term engineering apprenticeship designed to build Data Engineering skills from pure data fundamentals and SQL mastery up to data pipelines, data warehousing, distributed processing, analytics/ML, and production architecture.

## Current Phase: Phase 0 — Environment & Engineering Foundations (Infrastructure V1)

```
[data/sample/*.csv]
        │
        ▼  Python loader (idempotent upsert via psycopg)
[PostgreSQL 16 (Docker)]  ◄── SQL exercises & validation scripts
```

### Technologies Used (Phase 0)

| Component | Technology | Why Now |
| :--- | :--- | :--- |
| Language & Runtime | Python 3.13 + `uv` virtual environment | Lightweight scripting, validation, and data loading |
| Relational Database | PostgreSQL `16.6-bookworm` (Docker) | Industry-standard RDBMS for SQL mastery and relational modeling |
| Containerization | Docker + Docker Compose | Reproducible local database without polluting Windows host |
| DB Driver & Testing | `psycopg[binary]`, `python-dotenv`, `pytest` | Clean DB access, env config, and automated verification |

## Prerequisites

Verified on Windows 11 Pro (x64, 4 cores / 8 threads, ~24 GB RAM):

- Docker Desktop (running WSL2 backend)
- Python 3.11–3.13 (Python 3.13.1 verified) and `uv` (or `pip`)
- Git 2.35+

## Quick Start

### 1. Configure environment variables

`.env` is pre-created from `.env.example` for local development (ignored by Git). Review or customize it if needed:

```powershell
Copy-Item .env.example .env  # if .env does not exist yet
```

### 2. Start PostgreSQL container

```powershell
docker compose up -d
```

Check health:

```powershell
docker compose ps
```

### 3. Activate Python environment (if not already synced)

Using `uv`:

```powershell
uv sync
```

Or using standard `venv` + `pip`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements\base.txt
```

### 4. Load the tiny sample dataset (idempotent)

```powershell
uv run python scripts/setup/load_sample_data.py
```

### 5. Validate environment & run tests

```powershell
uv run python scripts/validation/validate_env.py
uv run pytest -v
```

### 6. Run interactive SQL via Docker `psql`

Because `psql` is not installed natively on the Windows host, connect via the container:

```powershell
docker compose exec postgres psql -U telecom_de -d telecom_lab
```

Or execute a `.sql` file directly:

```powershell
Get-Content sql/exercises/01_first_exploration.sql | docker compose exec -T postgres psql -U telecom_de -d telecom_lab
```

## Stop & Reset Commands

- **Stop database (preserves data):**
  ```powershell
  docker compose stop
  ```
- **Stop and remove container (preserves named volume `pg_data`):**
  ```powershell
  docker compose down
  ```
- **Full reset (WARNING: deletes all database data in `pg_data`):**
  ```powershell
  docker compose down -v
  ```

## Repository Structure (Phase 0)

- `data/sample/` — Deterministic tiny Telecom CSV dataset
- `docs/` — Roadmap, progress tracker, architecture docs, ADRs, data dictionary, lessons
- `exercises/phase_0/` — Hands-on environment and data discovery tasks
- `infra/postgres/` — Initial DDL schema (`init.sql`)
- `scripts/setup/` — Idempotent sample data loader
- `scripts/validation/` — Environment & DB health validator
- `sql/exercises/` — Progressive SQL exercises
- `src/common/` — Shared config, logging, and PostgreSQL connection helpers
- `tests/` — Unit and integration tests

## Troubleshooting

- **Docker daemon error / connection refused:** Ensure Docker Desktop is running (`wsl -l -v` shows `docker-desktop Running`).
- **Slow PostgreSQL connection (~130s delay on Windows):** Ensure `POSTGRES_HOST=127.0.0.1` in `.env` rather than `localhost`. Because Docker maps `127.0.0.1:5432`, `localhost` can cause `libpq`/`psycopg` to wait for IPv6 (`::1`) timeout before falling back to IPv4.
- **Port `5432` already in use:** Change `POSTGRES_PORT` in `.env` (e.g., to `5433`) and restart with `docker compose up -d`.
- **Table missing on first start:** If `pg_data` volume existed before `init.sql` was added, inspect logs (`docker compose logs postgres`). Only reset with `docker compose down -v` if you intentionally want a clean database.
