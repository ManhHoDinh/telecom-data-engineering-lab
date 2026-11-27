# ADR-001: Initial Phase 0 Stack (PostgreSQL in Docker + Python/uv + Tiny Sample Dataset)

- **Status:** Accepted
- **Date:** 2026-11-27
- **Phase:** Phase 0 — Environment & Engineering Foundations

## Context

The local workstation runs Windows 11 Pro with 4 cores / 8 threads, ~23.7 GB RAM (~7.9 GB free), and ~27.5 GB free on `D:\` (~35.7 GB on `C:\`). Python 3.13, `uv`, Git, and Docker Desktop (WSL2) are installed. No native PostgreSQL server or `psql` client is installed on Windows, and `postgres:16.6-bookworm` is already cached in Docker.

## Decision

1. Run **PostgreSQL 16.6** (`postgres:16.6-bookworm`) in **Docker Compose** on port `5432` with a `512m` memory limit and named volume `pg_data`.
2. Use **Python 3.13** managed via **`uv`** (with `pyproject.toml` and `requirements/base.txt` fallback for `pip`).
3. Keep Python dependencies minimal in Phase 0: `psycopg[binary]`, `python-dotenv`, and `pytest`.
4. Start with a deterministic **`tiny` sample dataset** (6 relational CSV tables, < 100 KB total).

## Alternatives Considered

- **SQLite only:** Zero setup, but lacks real PostgreSQL SQL dialect features (window functions nuances, `EXPLAIN ANALYZE` plans, schemas, `UPSERT`, roles, partitioning) needed in Phase 2+.
- **Native PostgreSQL installer on Windows:** Harder to reset cleanly, leaves background OS services running, and differs from Linux container workflows.
- **Full stack immediately (Postgres + Airflow + Spark + Kafka + Metabase):** Would consume > 6–8 GB RAM and > 10 GB disk immediately while hiding foundational data engineering concepts behind tool configuration.

## Trade-offs

- **Pros:** Fast startup, clean isolation, reproducible across machines, uses cached image, leaves > 7 GB RAM free.
- **Cons:** Requires Docker Desktop running; `psql` must be invoked via `docker compose exec` unless installed locally.

## Failure Modes & Recovery

- **Docker daemon stopped:** Start Docker Desktop; `validate_env.py` detects and reports daemon unavailability clearly.
- **Port 5432 conflict:** Change `POSTGRES_PORT` in `.env` and recreate the container (`docker compose up -d`).
- **Corrupted local test DB:** Recreate via `docker compose down -v && docker compose up -d` and rerun `load_sample_data.py`.

## Scaling Question (10x / 100x Growth)

At `tiny`/`small` scales (thousands to hundreds of thousands of rows), single-node PostgreSQL in Docker is more than sufficient. When usage/network events reach millions of rows in Phase 8, we will introduce columnar Parquet storage and benchmark DuckDB and PySpark against PostgreSQL rather than guessing.
