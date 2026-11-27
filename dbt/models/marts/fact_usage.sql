select
    u.usage_id,
    to_char(u.usage_date, 'YYYYMMDD')::integer as date_key,
    u.usage_date,
    s.subscription_sk,
    s.subscription_id,
    s.customer_sk,
    s.customer_id,
    s.plan_sk,
    c.cell_sk,
    u.tower_id as cell_id,
    md5(c.region_id) as region_sk,
    md5(c.tech_code) as network_technology_sk,
    u.data_mb,
    u.voice_minutes,
    u.sms_count,
    u.avg_throughput_mbps
from {{ ref('stg_usage_records') }} as u
inner join {{ ref('dim_subscription') }} as s
    on u.subscription_id = s.subscription_id
inner join {{ ref('dim_cell') }} as c
    on u.tower_id = c.cell_id
