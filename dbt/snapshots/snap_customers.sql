{% snapshot snap_customers %}

{{
    config(
      target_schema='gold_snapshots',
      unique_key='customer_id',
      strategy='check',
      check_cols=['region_id', 'segment', 'status'],
    )
}}

select
    customer_id,
    region_id,
    segment,
    age_group,
    signup_date,
    status
from {{ source('silver', 'customers') }}

{% endsnapshot %}
