# Architecture Overview — Telecom Data Intelligence Platform

## 1. End-to-End Platform Architecture

```mermaid
flowchart TB
    subgraph SRC["🔧 Data Generation (Phase 3)"]
        GEN["Synthetic Telecom Generator\n15 Entities • Seed 42\nSchema v1→v2 • Defect Injection"]
        PRESET["Presets: tiny | small | medium | large\nHardware Guardrails"]
    end

    subgraph BRONZE["🥉 Bronze Layer (Phase 4)"]
        RAW["bronze.raw_records\nJSONB Payloads\nschema_version tracking"]
    end

    subgraph QUALITY["🛡️ Quality Gate"]
        PROF["Data Profiler\nnulls • distinct • ranges"]
        NORM["Normalizer\nformat standardization"]
        DEDUP["Deduplicator\nprimary key dedup"]
        FKVAL["FK & Range Validator\nreferential integrity checks"]
    end

    subgraph QUARANTINE["⚠️ Quarantine"]
        QUAR_DB["silver.quarantine_records"]
        QUAR_FILE["data/quarantine/*.jsonl"]
    end

    subgraph SILVER["🥈 Silver Layer (Phase 4)"]
        SIL_TBL["15 Clean Relational Tables\nIdempotent UPSERT"]
        WM["ops.watermarks\n7-day lookback"]
        OBS["ops.pipeline_runs\nReconciliation & Retry"]
    end

    subgraph GOLD["🥇 Gold Layer (Phase 6 — dbt)"]
        subgraph DIM["Dimensions"]
            D1["dim_date"]
            D2["dim_region"]
            D3["dim_network_technology"]
            D4["dim_cell"]
            D5["dim_plan"]
            D6["dim_customer"]
            D7["dim_subscription"]
        end
        subgraph FACT["Facts"]
            F1["fact_usage"]
            F2["fact_recharge"]
            F3["fact_network_events"]
            F4["fact_network_performance"]
            F5["fact_complaints"]
            F6["fact_subscriber_snapshot"]
        end
        SCD["snap_customers\nSCD Type 2"]
        INT["int_customer_experience_daily\nIntermediate View"]
    end

    subgraph CONSUME["📊 Consumption Layer"]
        LAKE["Parquet Lakehouse\nPyArrow + DuckDB OLAP"]
        BI["BI Dashboard & RCA\nHTML + JSON + Metabase SQL"]
        ML_OUT["ML Pipeline\nClustering • Churn RF\nCongestion RF • Forecasting"]
    end

    GEN --> RAW
    PRESET -.-> GEN
    RAW --> PROF --> NORM --> DEDUP --> FKVAL
    FKVAL -->|"❌ Invalid"| QUAR_DB & QUAR_FILE
    FKVAL -->|"✅ Valid"| SIL_TBL
    SIL_TBL --> WM & OBS
    SIL_TBL --> DIM & FACT
    DIM & FACT --> SCD & INT
    FACT --> LAKE
    FACT --> BI
    FACT --> ML_OUT
    SIL_TBL -->|"Feature Eng"| ML_OUT

    style SRC fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style BRONZE fill:#fff3e0,stroke:#e65100,stroke-width:2px
    style QUALITY fill:#fce4ec,stroke:#c62828,stroke-width:2px
    style QUARANTINE fill:#fff9c4,stroke:#f57f17,stroke-width:2px
    style SILVER fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style GOLD fill:#fff8e1,stroke:#ff8f00,stroke-width:2px
    style CONSUME fill:#ede7f6,stroke:#4527a0,stroke-width:2px
```

---

## 2. Star Schema — Entity Relationship Diagram

```mermaid
erDiagram
    dim_date {
        int date_key PK
        date full_date
        int year
        int month
        int day
        int day_of_week
        boolean is_weekend
    }

    dim_region {
        string region_sk PK
        string region_id
        string region_name
        string area_type
        int population
    }

    dim_network_technology {
        string tech_sk PK
        string tech_code
        string tech_name
        string generation
        decimal max_throughput_mbps
    }

    dim_cell {
        string cell_sk PK
        string cell_id
        string region_id FK
        string tech_code FK
        string area_type
        decimal capacity_mbps
        decimal latitude
        decimal longitude
    }

    dim_plan {
        string plan_sk PK
        string plan_id
        string plan_name
        decimal price_vnd
        int data_limit_mb
        int voice_limit_min
        int sms_limit
    }

    dim_customer {
        string customer_sk PK
        string customer_id
        string customer_name
        string region_id FK
        string area_type
        string segment
        date signup_date
        string status
    }

    dim_subscription {
        string subscription_sk PK
        string subscription_id
        string customer_id FK
        string plan_id FK
        date activation_date
        date expiration_date
        string status
    }

    fact_usage {
        string usage_id PK
        string customer_id FK
        string subscription_id FK
        string cell_id FK
        int date_key FK
        date usage_date
        decimal data_mb
        decimal voice_minutes
        int sms_count
        decimal avg_throughput_mbps
    }

    fact_recharge {
        string recharge_id PK
        string customer_id FK
        string subscription_id FK
        int date_key FK
        date recharge_date
        decimal amount_vnd
        string channel
    }

    fact_network_events {
        string event_id PK
        string cell_id FK
        int date_key FK
        string event_type
        timestamp event_timestamp
        int duration_minutes
        string severity
    }

    fact_network_performance {
        string perf_id PK
        string cell_sk FK
        int date_key FK
        string cell_id
        date metric_date
        decimal congestion_pct
        decimal drop_rate_pct
        decimal avg_throughput_mbps
        int outage_minutes
    }

    fact_complaints {
        string complaint_id PK
        string customer_id FK
        int date_key FK
        date complaint_date
        string category
        string status
        string resolution
    }

    fact_subscriber_snapshot {
        string snapshot_id PK
        string customer_id FK
        int date_key FK
        string plan_id
        string status
        decimal arpu_vnd
    }

    dim_date ||--o{ fact_usage : "date_key"
    dim_date ||--o{ fact_recharge : "date_key"
    dim_date ||--o{ fact_network_events : "date_key"
    dim_date ||--o{ fact_network_performance : "date_key"
    dim_date ||--o{ fact_complaints : "date_key"
    dim_date ||--o{ fact_subscriber_snapshot : "date_key"
    dim_customer ||--o{ fact_usage : "customer_id"
    dim_customer ||--o{ fact_recharge : "customer_id"
    dim_customer ||--o{ fact_complaints : "customer_id"
    dim_customer ||--o{ fact_subscriber_snapshot : "customer_id"
    dim_subscription ||--o{ fact_usage : "subscription_id"
    dim_subscription ||--o{ fact_recharge : "subscription_id"
    dim_cell ||--o{ fact_usage : "cell_id"
    dim_cell ||--o{ fact_network_events : "cell_id"
    dim_cell ||--o{ fact_network_performance : "cell_sk"
    dim_region ||--o{ dim_cell : "region_id"
    dim_region ||--o{ dim_customer : "region_id"
    dim_network_technology ||--o{ dim_cell : "tech_code"
    dim_plan ||--o{ dim_subscription : "plan_id"
    dim_customer ||--o{ dim_subscription : "customer_id"
```

---

## 3. Data Pipeline Flow — Medallion Architecture

```mermaid
flowchart LR
    subgraph EXTRACT["Extract"]
        CSV["CSV Files\n6 entity types"]
        JSONL["JSONL Files\n9 entity types"]
    end

    subgraph TRANSFORM["Transform & Validate"]
        direction TB
        P1["Parse & Normalize\ndate formats • encoding"]
        P2["Dedup by PK\nhash-based detection"]
        P3["FK Validation\nreferential integrity"]
        P4["Range Checks\namount > 0 • valid dates"]
    end

    subgraph LOAD["Load"]
        direction TB
        UPSERT["Idempotent UPSERT\nON CONFLICT DO UPDATE"]
        WATER["Watermark Update\n7-day lookback window"]
        RECON["Reconciliation\nread = loaded + quarantine + dups"]
    end

    subgraph DBT["dbt Build"]
        direction TB
        SNAP["Snapshots\nSCD Type 2"]
        STAGE["Staging Views\n7 source refs"]
        INTER["Intermediate\nCustomer Experience Daily"]
        MARTS["Marts\n7 dims + 6 facts"]
        TEST["41 Data Tests\nnot_null • unique • accepted_values"]
    end

    CSV & JSONL --> P1 --> P2 --> P3 --> P4
    P4 -->|"✅"| UPSERT --> WATER --> RECON
    P4 -->|"❌"| QUAR["Quarantine\nJSONL + DB"]
    RECON --> SNAP --> STAGE --> INTER --> MARTS --> TEST

    style EXTRACT fill:#e3f2fd,stroke:#1565c0
    style TRANSFORM fill:#fce4ec,stroke:#c62828
    style LOAD fill:#e8f5e9,stroke:#2e7d32
    style DBT fill:#fff8e1,stroke:#ff8f00
```

---

## 4. Infrastructure Stack

```mermaid
flowchart TB
    subgraph HOST["🖥️ Host: Windows 11 Pro"]
        subgraph DOCKER["Docker Desktop (WSL2)"]
            PG["PostgreSQL 16.6\n127.0.0.1:5432\n512MB memory limit\nVolume: telecom_pg_data"]
        end

        subgraph PYTHON["Python 3.13 Virtual Environment"]
            UV["uv package manager"]
            CORE["Core Stack:\npsycopg • dbt-postgres\nduckdb • pyarrow\npandas • scikit-learn"]
            PYTEST["pytest test runner"]
        end

        subgraph OPTIONAL["Optional Profiles (infra/optional-stack.compose.yml)"]
            MINIO["MinIO S3\n:9000/:9001"]
            META["Metabase BI\n:3000"]
            KAFKA["Kafka + ZK\n:9092/:2181"]
            SPARK["Spark Master+Worker\n:8080/:7077"]
        end

        subgraph STORAGE["Local File System"]
            RAW_D["data/raw/\nGenerated CSVs & JSONLs"]
            LAKE_D["data/processed/lakehouse/\n14 Parquet tables"]
            QUAR_D["data/quarantine/\nRejected records"]
            DASH_D["dashboards/\nHTML + JSON reports"]
            ML_D["ml/evaluation/\nModel metrics & predictions"]
        end
    end

    PG <-->|"psycopg\n(TCP)"| CORE
    CORE --> LAKE_D
    CORE --> RAW_D
    CORE --> QUAR_D
    CORE --> DASH_D
    CORE --> ML_D
    PG -.->|"Optional"| META

    style HOST fill:#fafafa,stroke:#424242,stroke-width:2px
    style DOCKER fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style PYTHON fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style OPTIONAL fill:#fff3e0,stroke:#e65100,stroke-width:1px,stroke-dasharray: 5 5
    style STORAGE fill:#f3e5f5,stroke:#6a1b9a,stroke-width:2px
```

---

## 5. ML Pipeline Architecture

```mermaid
flowchart TB
    subgraph FEATURES["Feature Engineering"]
        CUST_F["Customer Features\n500 customers × 17 features\ntenure • usage • throughput\ncomplaints • recharges • drop rate"]
        CELL_F["Cell Congestion Features\n1,848 cell-day rows\nlag-based temporal features\nrolling 3-day windows"]
    end

    subgraph MODELS["ML Models"]
        CLUST["Customer Segmentation\nK-Means • Hierarchical\nDBSCAN • PCA visualization"]
        CHURN["Churn Classifier\nRandom Forest\nROC-AUC: 0.9567"]
        CONG["Congestion Risk\nRandom Forest\nF1: 0.3764"]
        FCAST["Traffic Forecast\n7-day MA Baseline: 31.50 GB MAE\nRandom Forest: 36.52 GB MAE"]
    end

    subgraph OUTPUT["Outputs"]
        ML_TBL["ml.* PostgreSQL tables\nPredictions persisted"]
        REPORT["ml/evaluation/\nml_metrics_report.json"]
        VIZ["PCA scatter plots\nFeature importance charts"]
    end

    CUST_F --> CLUST & CHURN
    CELL_F --> CONG & FCAST
    CLUST & CHURN & CONG & FCAST --> ML_TBL & REPORT & VIZ

    style FEATURES fill:#e3f2fd,stroke:#1565c0
    style MODELS fill:#fff8e1,stroke:#ff8f00
    style OUTPUT fill:#e8f5e9,stroke:#2e7d32
```

---

## 6. Learning Curriculum Progression

```mermaid
flowchart LR
    P0["Phase 0\nEnvironment\n& Foundations"]
    P1["Phase 1\nPure Data\nFundamentals"]
    P2["Phase 2\nSQL\nMastery"]
    P3["Phase 3\nSynthetic Data\nGeneration"]
    P4["Phase 4\nELT\nPipelines"]
    P5["Phase 5\nLocal\nInfrastructure"]
    P6["Phase 6\ndbt\nWarehouse"]
    P7["Phase 7\nBI Reports\n& Analytics"]
    P8["Phase 8\nBenchmark\n& Spark"]
    P9["Phase 9\nML &\nForecasting"]

    P0 --> P1 --> P2 --> P3 --> P4 --> P5 --> P6 --> P7 --> P8 --> P9

    style P0 fill:#c8e6c9,stroke:#2e7d32
    style P1 fill:#c8e6c9,stroke:#2e7d32
    style P2 fill:#c8e6c9,stroke:#2e7d32
    style P3 fill:#c8e6c9,stroke:#2e7d32
    style P4 fill:#c8e6c9,stroke:#2e7d32
    style P5 fill:#c8e6c9,stroke:#2e7d32
    style P6 fill:#c8e6c9,stroke:#2e7d32
    style P7 fill:#c8e6c9,stroke:#2e7d32
    style P8 fill:#c8e6c9,stroke:#2e7d32
    style P9 fill:#c8e6c9,stroke:#2e7d32
```

---

## Hardware-Conscious Design

- **Always-On Core:** PostgreSQL `16.6-bookworm` (`512m` memory cap) + Python 3.13 `.venv` (`dbt-postgres`, `duckdb`, `pyarrow`, `scikit-learn`).
- **Optional Heavy Profiles (`infra/optional-stack.compose.yml`):** MinIO (`--profile minio`), Metabase (`--profile metabase`), Kafka (`--profile kafka`), and Apache Spark (`--profile spark`), separated to protect the host's ~8 GB free RAM and ~35 GB free `C:\` disk space.
- **Dataset Guardrails:** `large` preset requires ≥5 GB free disk and blocks on constrained hardware with a clear error message.
