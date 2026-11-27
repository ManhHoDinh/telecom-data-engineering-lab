-- Phase 4 & 9 Schemas: ops (observability), bronze (raw), silver (clean/quarantine), ml (predictions)

CREATE SCHEMA IF NOT EXISTS ops;
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS ml;

-- ==================== OPS (Observability & Watermarks) ====================
CREATE TABLE IF NOT EXISTS ops.pipeline_runs (
    run_id VARCHAR(64) PRIMARY KEY,
    pipeline_name VARCHAR(64) NOT NULL,
    run_mode VARCHAR(24) NOT NULL,
    source_dir TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ,
    status VARCHAR(24) NOT NULL CHECK (status IN ('RUNNING', 'SUCCEEDED', 'FAILED')),
    rows_read INTEGER NOT NULL DEFAULT 0,
    rows_loaded INTEGER NOT NULL DEFAULT 0,
    rows_quarantined INTEGER NOT NULL DEFAULT 0,
    duplicates_removed INTEGER NOT NULL DEFAULT 0,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS ops.pipeline_watermarks (
    entity_name VARCHAR(64) PRIMARY KEY,
    last_watermark_date DATE NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==================== BRONZE (Raw Landing) ====================
CREATE TABLE IF NOT EXISTS bronze.raw_records (
    bronze_id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(64) NOT NULL,
    entity_name VARCHAR(64) NOT NULL,
    record_key VARCHAR(64),
    source_file VARCHAR(128) NOT NULL,
    schema_version VARCHAR(16) NOT NULL DEFAULT 'v1',
    raw_payload JSONB NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_bronze_entity_run
    ON bronze.raw_records (entity_name, run_id);

-- ==================== SILVER (Quarantine & Clean Entities) ====================
CREATE TABLE IF NOT EXISTS silver.quarantine_records (
    quarantine_id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(64) NOT NULL,
    entity_name VARCHAR(64) NOT NULL,
    record_key VARCHAR(64),
    reason TEXT NOT NULL,
    raw_payload JSONB NOT NULL,
    quarantined_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS silver.regions (
    region_id VARCHAR(16) PRIMARY KEY,
    region_name VARCHAR(100) NOT NULL,
    area_type VARCHAR(20) NOT NULL,
    population_estimate INTEGER NOT NULL CHECK (population_estimate > 0)
);

CREATE TABLE IF NOT EXISTS silver.network_technologies (
    tech_code VARCHAR(10) PRIMARY KEY,
    standard_name VARCHAR(64) NOT NULL,
    theoretical_max_mbps NUMERIC(8, 2) NOT NULL,
    base_latency_ms NUMERIC(8, 2) NOT NULL,
    nominal_capacity_mbps INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.cell_towers (
    tower_id VARCHAR(16) PRIMARY KEY,
    region_id VARCHAR(16) NOT NULL REFERENCES silver.regions (region_id),
    technology VARCHAR(10) NOT NULL REFERENCES silver.network_technologies (tech_code),
    capacity_mbps INTEGER NOT NULL CHECK (capacity_mbps > 0),
    status VARCHAR(20) NOT NULL,
    installed_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.mobile_plans (
    plan_id VARCHAR(16) PRIMARY KEY,
    plan_name VARCHAR(100) NOT NULL,
    billing_type VARCHAR(20) NOT NULL,
    monthly_fee_vnd NUMERIC(12, 2) NOT NULL CHECK (monthly_fee_vnd >= 0),
    data_allowance_gb NUMERIC(8, 2) NOT NULL CHECK (data_allowance_gb >= 0),
    voice_minutes INTEGER NOT NULL CHECK (voice_minutes >= 0)
);

CREATE TABLE IF NOT EXISTS silver.customers (
    customer_id VARCHAR(16) PRIMARY KEY,
    region_id VARCHAR(16) NOT NULL REFERENCES silver.regions (region_id),
    segment VARCHAR(20) NOT NULL,
    age_group VARCHAR(16),
    signup_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.subscriptions (
    subscription_id VARCHAR(16) PRIMARY KEY,
    customer_id VARCHAR(16) NOT NULL REFERENCES silver.customers (customer_id),
    plan_id VARCHAR(16) NOT NULL REFERENCES silver.mobile_plans (plan_id),
    activation_date DATE NOT NULL,
    expiration_date DATE,
    status VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.network_maintenance (
    maintenance_id VARCHAR(16) PRIMARY KEY,
    tower_id VARCHAR(16) NOT NULL REFERENCES silver.cell_towers (tower_id),
    maintenance_date DATE NOT NULL,
    start_hour SMALLINT NOT NULL CHECK (start_hour BETWEEN 0 AND 23),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    reason VARCHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.network_outages (
    outage_id VARCHAR(16) PRIMARY KEY,
    tower_id VARCHAR(16) NOT NULL REFERENCES silver.cell_towers (tower_id),
    region_id VARCHAR(16) NOT NULL REFERENCES silver.regions (region_id),
    outage_date DATE NOT NULL,
    start_hour SMALLINT NOT NULL CHECK (start_hour BETWEEN 0 AND 23),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    root_cause VARCHAR(64) NOT NULL,
    severity VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.network_performance_metrics (
    metric_id VARCHAR(24) PRIMARY KEY,
    tower_id VARCHAR(16) NOT NULL REFERENCES silver.cell_towers (tower_id),
    region_id VARCHAR(16) NOT NULL REFERENCES silver.regions (region_id),
    metric_date DATE NOT NULL,
    technology VARCHAR(10) NOT NULL,
    availability_pct NUMERIC(5, 2) NOT NULL CHECK (availability_pct BETWEEN 0 AND 100),
    accessibility_pct NUMERIC(5, 2) NOT NULL CHECK (accessibility_pct BETWEEN 0 AND 100),
    drop_rate_pct NUMERIC(5, 2) NOT NULL CHECK (drop_rate_pct BETWEEN 0 AND 100),
    avg_throughput_mbps NUMERIC(8, 2) NOT NULL CHECK (avg_throughput_mbps >= 0),
    p95_latency_ms NUMERIC(8, 2) NOT NULL CHECK (p95_latency_ms >= 0),
    congestion_pct NUMERIC(5, 2) NOT NULL CHECK (congestion_pct BETWEEN 0 AND 100)
);

CREATE TABLE IF NOT EXISTS silver.usage_records (
    usage_id VARCHAR(24) PRIMARY KEY,
    subscription_id VARCHAR(16) NOT NULL REFERENCES silver.subscriptions (subscription_id),
    tower_id VARCHAR(16) NOT NULL REFERENCES silver.cell_towers (tower_id),
    usage_date DATE NOT NULL,
    data_mb NUMERIC(12, 2) NOT NULL CHECK (data_mb >= 0),
    voice_minutes INTEGER NOT NULL CHECK (voice_minutes >= 0),
    sms_count INTEGER NOT NULL CHECK (sms_count >= 0),
    avg_throughput_mbps NUMERIC(8, 2) CHECK (avg_throughput_mbps IS NULL OR avg_throughput_mbps >= 0)
);

CREATE TABLE IF NOT EXISTS silver.recharge_transactions (
    recharge_id VARCHAR(24) PRIMARY KEY,
    subscription_id VARCHAR(16) NOT NULL REFERENCES silver.subscriptions (subscription_id),
    customer_id VARCHAR(16) NOT NULL REFERENCES silver.customers (customer_id),
    recharge_date DATE NOT NULL,
    amount_vnd NUMERIC(12, 2) NOT NULL CHECK (amount_vnd >= 0),
    channel VARCHAR(32) NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.complaints (
    complaint_id VARCHAR(24) PRIMARY KEY,
    customer_id VARCHAR(16) NOT NULL REFERENCES silver.customers (customer_id),
    subscription_id VARCHAR(16) NOT NULL REFERENCES silver.subscriptions (subscription_id),
    tower_id VARCHAR(16) NOT NULL REFERENCES silver.cell_towers (tower_id),
    complaint_date DATE NOT NULL,
    category VARCHAR(32) NOT NULL,
    resolution_status VARCHAR(24) NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.churn_events (
    churn_id VARCHAR(24) PRIMARY KEY,
    customer_id VARCHAR(16) NOT NULL REFERENCES silver.customers (customer_id),
    subscription_id VARCHAR(16) NOT NULL REFERENCES silver.subscriptions (subscription_id),
    churn_date DATE NOT NULL,
    churn_reason VARCHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.network_sessions (
    session_id VARCHAR(24) PRIMARY KEY,
    subscription_id VARCHAR(16) NOT NULL REFERENCES silver.subscriptions (subscription_id),
    tower_id VARCHAR(16) NOT NULL REFERENCES silver.cell_towers (tower_id),
    session_timestamp TIMESTAMPTZ NOT NULL,
    duration_sec INTEGER NOT NULL CHECK (duration_sec >= 0),
    data_mb NUMERIC(10, 2) NOT NULL CHECK (data_mb >= 0),
    throughput_mbps NUMERIC(8, 2) NOT NULL CHECK (throughput_mbps >= 0),
    dropped BOOLEAN NOT NULL,
    schema_version VARCHAR(16) NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.network_events (
    event_id VARCHAR(24) PRIMARY KEY,
    tower_id VARCHAR(16) NOT NULL REFERENCES silver.cell_towers (tower_id),
    subscription_id VARCHAR(16),
    event_type VARCHAR(32) NOT NULL,
    severity VARCHAR(16) NOT NULL,
    event_timestamp TIMESTAMPTZ NOT NULL,
    schema_version VARCHAR(16) NOT NULL,
    firmware_version VARCHAR(32),
    signal_rsrp_dbm NUMERIC(6, 2)
);

-- Indexes for Phase 2 Performance & Phase 4 Incremental queries
CREATE INDEX IF NOT EXISTS idx_silver_usage_date ON silver.usage_records (usage_date);
CREATE INDEX IF NOT EXISTS idx_silver_usage_tower ON silver.usage_records (tower_id, usage_date);
CREATE INDEX IF NOT EXISTS idx_silver_recharge_date ON silver.recharge_transactions (recharge_date);
CREATE INDEX IF NOT EXISTS idx_silver_perf_date_region ON silver.network_performance_metrics (metric_date, region_id);
CREATE INDEX IF NOT EXISTS idx_silver_sessions_ts ON silver.network_sessions (session_timestamp);
