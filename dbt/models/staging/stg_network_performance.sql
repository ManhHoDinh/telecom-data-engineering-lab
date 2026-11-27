select
    metric_id,
    tower_id,
    region_id,
    metric_date,
    technology,
    availability_pct,
    accessibility_pct,
    drop_rate_pct,
    avg_throughput_mbps,
    p95_latency_ms,
    congestion_pct
from {{ source('silver', 'network_performance_metrics') }}
