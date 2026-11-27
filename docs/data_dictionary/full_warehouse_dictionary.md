# Full Warehouse & Platform Data Dictionary (`silver`, `gold`, `ml`, `ops`)

## Medallion Layers

| Schema | Role | Mutability |
| :--- | :--- | :--- |
| `bronze` | Raw JSONB landing (`bronze.raw_records`) preserving source payloads & schema versions | Append-only |
| `silver` | Cleaned, deduplicated, normalized, FK-validated relational entities + `quarantine_records` | Idempotent Upsert |
| `gold` | Kimball Star Schema (`dim_*`, `fact_*`) built by dbt Core | Rebuild / Snapshot |
| `gold_snapshots` | SCD Type 2 history (`snap_customers`) tracking attribute changes over time | Type 2 History |
| `ml` | Persisted ML outputs (`customer_segments`, `churn_predictions`, `congestion_predictions`, `traffic_forecasts`) | Scored Snapshot |
| `ops` | Pipeline execution audit (`pipeline_runs`) & incremental watermarks (`pipeline_watermarks`) | Operational |

## Gold Star Schema Grain Reference

| Table | Type | Grain (1 row represents...) | Primary Key |
| :--- | :--- | :--- | :--- |
| `gold.dim_date` | Dimension | 1 calendar day | `date_key` |
| `gold.dim_region` | Dimension | 1 telecom operating region | `region_sk` |
| `gold.dim_network_technology` | Dimension | 1 radio access technology (2G/3G/4G_LTE/5G) | `network_technology_sk` |
| `gold.dim_cell` | Dimension | 1 cell tower site | `cell_sk` |
| `gold.dim_plan` | Dimension | 1 commercial mobile plan | `plan_sk` |
| `gold.dim_customer` | Dimension | 1 customer account | `customer_sk` |
| `gold.dim_subscription` | Dimension | 1 subscription SIM/contract | `subscription_sk` |
| `gold.fact_usage` | Fact | 1 validated daily subscription-tower usage record | `usage_id` |
| `gold.fact_recharge` | Fact | 1 validated recharge or billing transaction | `recharge_id` |
| `gold.fact_network_events` | Fact | 1 network telemetry event (`v1` or `v2`) | `event_id` |
| `gold.fact_network_performance` | Fact | 1 cell tower x 1 calendar day KPI & outage summary | `metric_id` |
| `gold.fact_complaints` | Fact | 1 customer complaint | `complaint_id` |
| `gold.fact_subscriber_snapshot` | Fact | 1 subscription x 1 calendar month snapshot | `snapshot_id` |
