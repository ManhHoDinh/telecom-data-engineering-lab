-- Reference Solutions for Phase 2 Exercises (02 to 05)
-- Dành cho việc đối chiếu SAU KHI bạn đã tự viết xong trong sql/exercises/.

-- [02 - Q1]
SELECT customer_id, region_id, segment, status
FROM silver.customers
WHERE segment = 'HIGH_VALUE' AND region_id = 'REG-HCM'
LIMIT 10;

-- [03 - Q1]
SELECT
    r.region_name,
    mp.billing_type,
    COUNT(*) AS tx_count,
    ROUND(SUM(rt.amount_vnd), 2) AS total_revenue_vnd
FROM silver.recharge_transactions AS rt
JOIN silver.subscriptions AS sub ON rt.subscription_id = sub.subscription_id
JOIN silver.mobile_plans AS mp ON sub.plan_id = mp.plan_id
JOIN silver.customers AS cu ON rt.customer_id = cu.customer_id
JOIN silver.regions AS r ON cu.region_id = r.region_id
GROUP BY r.region_name, mp.billing_type
ORDER BY total_revenue_vnd DESC;

-- [03 - Q4]
SELECT tower_id, outage_date AS event_date, 'OUTAGE' AS event_kind, duration_minutes
FROM silver.network_outages
UNION ALL
SELECT tower_id, maintenance_date AS event_date, 'MAINTENANCE' AS event_kind, duration_minutes
FROM silver.network_maintenance
ORDER BY event_date DESC;

-- [04 - Q1]
WITH latest_day AS (
    SELECT MAX(metric_date) AS max_date FROM silver.network_performance_metrics
),
ranked AS (
    SELECT
        p.region_id,
        p.tower_id,
        p.technology,
        p.avg_throughput_mbps,
        DENSE_RANK() OVER (PARTITION BY p.region_id ORDER BY p.avg_throughput_mbps DESC) AS rnk
    FROM silver.network_performance_metrics AS p
    JOIN latest_day AS ld ON p.metric_date = ld.max_date
)
SELECT region_id, tower_id, technology, avg_throughput_mbps, rnk
FROM ranked
WHERE rnk <= 3
ORDER BY region_id, rnk;

-- [04 - Q2]
WITH daily_rev AS (
    SELECT recharge_date, SUM(amount_vnd) AS daily_revenue_vnd
    FROM silver.recharge_transactions
    GROUP BY recharge_date
)
SELECT
    recharge_date,
    ROUND(daily_revenue_vnd, 2) AS daily_revenue_vnd,
    ROUND(SUM(daily_revenue_vnd) OVER (ORDER BY recharge_date), 2) AS running_total_vnd,
    ROUND(
        AVG(daily_revenue_vnd) OVER (
            ORDER BY recharge_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_7d_avg_vnd
FROM daily_rev
ORDER BY recharge_date;

-- [04 - Q3]
WITH daily_usage AS (
    SELECT usage_date, SUM(data_mb) AS total_data_mb
    FROM silver.usage_records
    GROUP BY usage_date
)
SELECT
    usage_date,
    ROUND(total_data_mb, 2) AS total_data_mb,
    ROUND(LAG(total_data_mb) OVER (ORDER BY usage_date), 2) AS prev_day_data_mb,
    ROUND(
        (total_data_mb - LAG(total_data_mb) OVER (ORDER BY usage_date))
        * 100.0
        / NULLIF(LAG(total_data_mb) OVER (ORDER BY usage_date), 0),
        2
    ) AS dod_growth_pct
FROM daily_usage
ORDER BY usage_date;
