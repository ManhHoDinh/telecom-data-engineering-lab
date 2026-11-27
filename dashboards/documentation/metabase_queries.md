# Metabase SQL Query Pack (Optional BI Profile)

If you start Metabase (`docker compose -f docker-compose.yml -f infra/optional-stack.compose.yml --profile metabase up -d`), connect it to PostgreSQL (`host: telecom_postgres`, `port: 5432`, `db: telecom_lab`) and use these queries from `gold`:

## 1. Executive Monthly Revenue & ARPU
```sql
SELECT
    year_month,
    COUNT(DISTINCT subscription_id) AS active_subs,
    ROUND(SUM(total_revenue_vnd), 2) AS revenue_vnd,
    ROUND(SUM(total_revenue_vnd) / NULLIF(COUNT(DISTINCT subscription_id), 0), 2) AS arpu_vnd
FROM gold.fact_subscriber_snapshot
GROUP BY year_month
ORDER BY year_month;
```

## 2. LTE vs 5G Throughput & Drop Rate Trend
```sql
SELECT
    p.metric_date,
    c.tech_code,
    ROUND(AVG(p.avg_throughput_mbps), 2) AS avg_throughput_mbps,
    ROUND(AVG(p.drop_rate_pct), 2) AS avg_drop_rate_pct,
    SUM(p.outage_minutes) AS outage_minutes
FROM gold.fact_network_performance AS p
JOIN gold.dim_cell AS c ON p.cell_sk = c.cell_sk
GROUP BY p.metric_date, c.tech_code
ORDER BY p.metric_date, c.tech_code;
```
