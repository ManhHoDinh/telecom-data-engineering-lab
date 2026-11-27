# Architecture Overview — Infrastructure V1 (Phase 0)

## Design Goal

Establish a minimal, reproducible, low-footprint local Data Engineering foundation tailored to the host machine:

- **OS:** Windows 11 Pro (x64)
- **CPU:** Intel Core i7-1195G7 (4 cores / 8 threads)
- **RAM:** ~23.7 GB total (~7.9 GB free at baseline)
- **Storage:** ~27.5 GB free on `D:\`, ~35.7 GB free on `C:\`

## V1 Architecture Diagram

```mermaid
flowchart LR
    subgraph LocalRepo["Local Repository (D:\\Data\\telecom-data-engineering-lab)"]
        CSV["data/sample/*.csv\n(Tiny Telecom Dataset)"]
        Loader["scripts/setup/load_sample_data.py\n(Python + psycopg)"]
        Validator["scripts/validation/validate_env.py\n& pytest suite"]
        SQL["infra/postgres/init.sql\n& sql/exercises/*.sql"]
    end

    subgraph Docker["Docker Desktop (WSL2)"]
        PG[("PostgreSQL 16.6-bookworm\nContainer: telecom_postgres\nPort: 5432\nMem limit: 512MB")]
        Vol[("Docker Volume:\npg_data")]
        PG --- Vol
    end

    CSV --> Loader
    Loader -->|"Idempotent UPSERT\n(TCP localhost:5432)"| PG
    SQL -->|"Schema Init & Queries"| PG
    Validator -->|"Health & Integrity Checks"| PG
```

## Storage & Resource Constraints

1. **Image Reuse:** Uses `postgres:16.6-bookworm` already cached locally (432 MB), saving disk space and avoiding unnecessary pulls.
2. **Memory Cap:** PostgreSQL container is capped at `512m` memory so the host retains plenty of RAM for IDE, browser, and future tools.
3. **Persistence:** Database state lives in the named Docker volume `pg_data` (inside WSL2 ext4), avoiding Windows NTFS bind-mount permission issues and slow I/O.
4. **Deferred Complexity:** No Airflow, dbt, MinIO, Spark, Kafka, or BI tools yet. Each will be added in later phases only when the curriculum introduces the problem they solve.
