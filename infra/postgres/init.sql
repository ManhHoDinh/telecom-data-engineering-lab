-- Phase 0 Initial Relational Schema for Telecom Data Engineering Lab
-- Target RDBMS: PostgreSQL 16

CREATE SCHEMA IF NOT EXISTS telecom;

CREATE TABLE IF NOT EXISTS telecom.regions (
    region_id VARCHAR(16) PRIMARY KEY,
    region_name VARCHAR(100) NOT NULL,
    area_type VARCHAR(20) NOT NULL CHECK (area_type IN ('Urban', 'Suburban', 'Rural')),
    population_estimate INTEGER NOT NULL CHECK (population_estimate > 0)
);

CREATE TABLE IF NOT EXISTS telecom.cell_towers (
    tower_id VARCHAR(16) PRIMARY KEY,
    region_id VARCHAR(16) NOT NULL REFERENCES telecom.regions (region_id),
    technology VARCHAR(10) NOT NULL CHECK (technology IN ('2G', '3G', '4G_LTE', '5G')),
    capacity_mbps INTEGER NOT NULL CHECK (capacity_mbps > 0),
    status VARCHAR(20) NOT NULL CHECK (status IN ('ACTIVE', 'MAINTENANCE', 'OUTAGE')),
    installed_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS telecom.mobile_plans (
    plan_id VARCHAR(16) PRIMARY KEY,
    plan_name VARCHAR(100) NOT NULL,
    billing_type VARCHAR(20) NOT NULL CHECK (billing_type IN ('PREPAID', 'POSTPAID')),
    monthly_fee_vnd NUMERIC(12, 2) NOT NULL CHECK (monthly_fee_vnd >= 0),
    data_allowance_gb NUMERIC(8, 2) NOT NULL CHECK (data_allowance_gb >= 0),
    voice_minutes INTEGER NOT NULL CHECK (voice_minutes >= 0)
);

CREATE TABLE IF NOT EXISTS telecom.customers (
    customer_id VARCHAR(16) PRIMARY KEY,
    region_id VARCHAR(16) NOT NULL REFERENCES telecom.regions (region_id),
    segment VARCHAR(20) NOT NULL CHECK (segment IN ('MASS', 'STANDARD', 'HIGH_VALUE', 'ENTERPRISE')),
    age_group VARCHAR(16),
    signup_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('ACTIVE', 'SUSPENDED', 'CHURNED'))
);

CREATE TABLE IF NOT EXISTS telecom.subscriptions (
    subscription_id VARCHAR(16) PRIMARY KEY,
    customer_id VARCHAR(16) NOT NULL REFERENCES telecom.customers (customer_id),
    plan_id VARCHAR(16) NOT NULL REFERENCES telecom.mobile_plans (plan_id),
    activation_date DATE NOT NULL,
    expiration_date DATE,
    status VARCHAR(20) NOT NULL CHECK (status IN ('ACTIVE', 'EXPIRED', 'CANCELLED')),
    CONSTRAINT chk_subscription_dates CHECK (
        expiration_date IS NULL OR expiration_date >= activation_date
    )
);

CREATE TABLE IF NOT EXISTS telecom.usage_records (
    usage_id VARCHAR(24) PRIMARY KEY,
    subscription_id VARCHAR(16) NOT NULL REFERENCES telecom.subscriptions (subscription_id),
    tower_id VARCHAR(16) NOT NULL REFERENCES telecom.cell_towers (tower_id),
    usage_date DATE NOT NULL,
    data_mb NUMERIC(10, 2) NOT NULL CHECK (data_mb >= 0),
    voice_minutes INTEGER NOT NULL CHECK (voice_minutes >= 0),
    sms_count INTEGER NOT NULL CHECK (sms_count >= 0),
    avg_throughput_mbps NUMERIC(8, 2) CHECK (avg_throughput_mbps IS NULL OR avg_throughput_mbps >= 0)
);
