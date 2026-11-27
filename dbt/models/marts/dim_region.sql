select
    md5(region_id) as region_sk,
    region_id,
    region_name,
    area_type,
    population_estimate
from {{ ref('stg_regions') }}
