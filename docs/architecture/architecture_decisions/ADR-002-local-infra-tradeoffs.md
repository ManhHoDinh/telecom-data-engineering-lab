# ADR-002: Local Infrastructure Trade-offs & Hardware-Guarded Optional Profiles

- **Status:** Accepted
- **Date:** 2026-11-27
- **Phases:** Phase 5 & Phase 8

## Context

On the host workstation:
- Free RAM is ~8–9 GB (23.7 GB total)
- `C:\` (where Docker Desktop stores its WSL2 `ext4.vhdx`) has ~35.7 GB free, and Docker already holds ~48 GB of images/build cache from prior projects
- Host JDK (`java`) is not installed

## Decision

1. Keep the **always-on core stack** minimal: PostgreSQL 16 (512 MB cap in Docker) + Python `.venv` running `dbt-postgres`, `duckdb`, `pyarrow`, and `scikit-learn` natively in-process.
2. Place heavy JVM/distributed services (**MinIO**, **Metabase**, **Kafka**, **Apache Spark**) in [infra/optional-stack.compose.yml](../../../infra/optional-stack.compose.yml) behind explicit Docker Compose `--profile` flags, never started together by default.
3. Provide a standalone HTML BI dashboard (`dashboards/telecom_executive_dashboard.html`) and Parquet + DuckDB local lakehouse (`data/processed/lakehouse/`) so full analytics, BI, and OLAP benchmarks run without pulling multi-GB containers.

## Consequences & 10x Scaling Path

- **1x–10x scale (< 10M rows):** PostgreSQL + DuckDB + Parquet runs in milliseconds on this laptop with < 1 GB memory overhead.
- **100x scale (100M+ rows / multi-node):** Enable `--profile minio` and `--profile spark` (or cloud object storage + distributed Spark/Trino), using the broadcast-join job in `spark/jobs/aggregate_network_kpis.py`.
