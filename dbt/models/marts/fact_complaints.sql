select
    cm.complaint_id,
    to_char(cm.complaint_date, 'YYYYMMDD')::integer as date_key,
    cm.complaint_date,
    cu.customer_sk,
    cm.customer_id,
    s.subscription_sk,
    cm.subscription_id,
    c.cell_sk,
    cm.tower_id as cell_id,
    md5(cu.region_id) as region_sk,
    cm.category,
    cm.resolution_status
from {{ source('silver', 'complaints') }} as cm
inner join {{ ref('dim_customer') }} as cu
    on cm.customer_id = cu.customer_id
inner join {{ ref('dim_subscription') }} as s
    on cm.subscription_id = s.subscription_id
inner join {{ ref('dim_cell') }} as c
    on cm.tower_id = c.cell_id
