select
    tower_id,
    region_id,
    technology,
    capacity_mbps,
    status,
    installed_date
from {{ source('silver', 'cell_towers') }}
