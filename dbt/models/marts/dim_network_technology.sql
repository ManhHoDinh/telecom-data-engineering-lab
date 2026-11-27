select
    md5(tech_code) as network_technology_sk,
    tech_code,
    standard_name,
    theoretical_max_mbps,
    base_latency_ms,
    nominal_capacity_mbps
from {{ source('silver', 'network_technologies') }}
