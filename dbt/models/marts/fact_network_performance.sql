with outage_daily as (
    select
        tower_id,
        outage_date,
        count(*) as outage_count,
        sum(duration_minutes) as outage_minutes
    from {{ source('silver', 'network_outages') }}
    group by tower_id, outage_date
)
select
    p.metric_id,
    to_char(p.metric_date, 'YYYYMMDD')::integer as date_key,
    p.metric_date,
    c.cell_sk,
    p.tower_id as cell_id,
    md5(p.region_id) as region_sk,
    md5(p.technology) as network_technology_sk,
    p.availability_pct,
    p.accessibility_pct,
    p.drop_rate_pct,
    p.avg_throughput_mbps,
    p.p95_latency_ms,
    p.congestion_pct,
    coalesce(o.outage_count, 0) as outage_count,
    coalesce(o.outage_minutes, 0) as outage_minutes
from {{ ref('stg_network_performance') }} as p
inner join {{ ref('dim_cell') }} as c
    on p.tower_id = c.cell_id
left join outage_daily as o
    on p.tower_id = o.tower_id
   and p.metric_date = o.outage_date
