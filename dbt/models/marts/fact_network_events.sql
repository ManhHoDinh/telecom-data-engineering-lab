select
    e.event_id,
    to_char(e.event_timestamp::date, 'YYYYMMDD')::integer as date_key,
    e.event_timestamp,
    c.cell_sk,
    e.tower_id as cell_id,
    md5(c.region_id) as region_sk,
    md5(c.tech_code) as network_technology_sk,
    s.subscription_sk,
    e.subscription_id,
    e.event_type,
    e.severity,
    e.schema_version,
    e.firmware_version,
    e.signal_rsrp_dbm
from {{ source('silver', 'network_events') }} as e
inner join {{ ref('dim_cell') }} as c
    on e.tower_id = c.cell_id
left join {{ ref('dim_subscription') }} as s
    on e.subscription_id = s.subscription_id
