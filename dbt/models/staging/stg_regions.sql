select
    region_id,
    region_name,
    area_type,
    population_estimate
from {{ source('silver', 'regions') }}
