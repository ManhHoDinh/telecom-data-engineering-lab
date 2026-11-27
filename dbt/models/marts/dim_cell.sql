select
    md5(t.tower_id) as cell_sk,
    t.tower_id as cell_id,
    t.region_id,
    r.region_name,
    r.area_type,
    t.technology as tech_code,
    t.capacity_mbps,
    t.status,
    t.installed_date
from {{ ref('stg_cell_towers') }} as t
left join {{ ref('stg_regions') }} as r
    on t.region_id = r.region_id
