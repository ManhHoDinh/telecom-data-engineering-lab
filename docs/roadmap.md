# Learning Roadmap — Telecom Data Engineering Lab

This roadmap follows a progressive build-and-learn sequence. Each phase unlocks only after the previous phase has a working, tested foundation and understood concepts.

| Phase | Title | Core Focus | Status |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Environment & Engineering Foundations | OS/hardware inspection, Git, Python venv/`uv`, Docker, PostgreSQL V1, validation, tests | `IN_PROGRESS` |
| **Phase 1** | Pure Data Fundamentals | Grain, PK/FK, data types, NULLs, duplicates, data quality, OLTP vs OLAP, data dictionary | `NOT_STARTED` |
| **Phase 2** | SQL Mastery | Basic → Intermediate → Advanced (window functions, cohorts) → Performance (`EXPLAIN ANALYZE`, indexes) | `NOT_STARTED` |
| **Phase 3** | Realistic Data Generation | Deterministic Python telecom generator (`tiny`/`small`/`medium`), realistic KPIs & injected defects | `NOT_STARTED` |
| **Phase 4** | Data Pipelines (Python + SQL) | ETL/ELT, watermarks, idempotency, upserts, deduplication, quarantine, logging, backfills | `NOT_STARTED` |
| **Phase 5** | Local Data Infrastructure | Progressive stack: V1 (Postgres) → V2 (dbt) → V3 (Airflow) → V4 (MinIO/Parquet) → V5 (Spark) → V6 (Kafka) | `NOT_STARTED` |
| **Phase 6** | Data Warehouse & Modeling | Bronze/Silver/Gold, Star Schema, SCD Type 1 & 2, facts & dimensions in SQL & dbt | `NOT_STARTED` |
| **Phase 7** | Complex Business Reporting | Executive, Network Performance (documented KPIs), Customer Experience, Revenue, Incident RCA | `NOT_STARTED` |
| **Phase 8** | Apache Spark & Big Data | Distributed concepts, PySpark, controlled benchmarks (Postgres vs DuckDB vs Pandas vs Spark) | `NOT_STARTED` |
| **Phase 9** | Advanced Analytics & ML | Reproducible feature pipelines, Clustering, Random Forest (churn/congestion), Forecasting | `NOT_STARTED` |
| **Phase 10** | Senior Data Engineering | System design, SLAs/SLOs, data contracts, observability, failure modes, CI/CD, trade-offs | `NOT_STARTED` |

## Hardware Guardrails

- Current machine: 4 cores / 8 threads, ~24 GB RAM (~8 GB free typical), ~27.5 GB free on `D:\` and ~35.7 GB free on `C:\`.
- Always check free RAM and disk before enabling heavy containers (Airflow, Spark, Kafka) or generating `medium`/`large` datasets.
