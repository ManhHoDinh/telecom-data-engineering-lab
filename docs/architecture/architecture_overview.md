# Architecture Overview — Telecom Data Intelligence Platform

## End-to-End Platform Flow (Phases 0–9 Implemented)

```mermaid
flowchart TB
    Gen["Phase 3: Synthetic Telecom Generator\n(tiny / small / medium / large)\nCSV + JSONL + Defect Injection"]
    Bronze["Phase 4: Bronze Layer\n(bronze.raw_records JSONB + schema_version)"]
    QGate["Quality Gate & Profiler\n(Normalize, Dedup, FK/Range Check)"]
    Quar["Quarantine\n(silver.quarantine_records + data/quarantine)"]
    Silver["Phase 4: Silver Layer\n(15 Clean Relational Tables + ops.watermarks)"]
    Dbt["Phase 6: dbt Core\n(Kimball Star Schema in gold + SCD2 Snapshot)"]
    Lake["Phase 5/8: Parquet Lakehouse\n(data/processed/lakehouse + DuckDB)"]
    BI["Phase 7: BI Reports & RCA\n(HTML Dashboard + JSON Summary)"]
    ML["Phase 9: Reproducible ML\n(Clustering, Churn/Congestion RF, Forecasting)\n-> ml.* tables"]

    Gen --> Bronze --> QGate
    QGate -->|Invalid| Quar
    QGate -->|Valid & Deduplicated| Silver
    Silver --> Dbt
    Dbt --> Lake
    Dbt --> BI
    Dbt --> ML
    Silver --> ML
```

## Hardware-Conscious Design

- **Always-On Core:** PostgreSQL `16.6-bookworm` (`512m` memory cap) + Python 3.13 `.venv` (`dbt-postgres`, `duckdb`, `pyarrow`, `scikit-learn`).
- **Optional Heavy Profiles (`infra/optional-stack.compose.yml`):** MinIO (`--profile minio`), Metabase (`--profile metabase`), Kafka (`--profile kafka`), and Apache Spark (`--profile spark`), separated to protect the host's ~8 GB free RAM and ~35 GB free `C:\` disk space.
