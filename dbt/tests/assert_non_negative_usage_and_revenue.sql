-- Singular dbt test: fails if any Gold fact contains negative usage or revenue
select 'fact_usage' as table_name, usage_id as record_id
from {{ ref('fact_usage') }}
where data_mb < 0 or voice_minutes < 0 or sms_count < 0

union all

select 'fact_recharge' as table_name, recharge_id as record_id
from {{ ref('fact_recharge') }}
where amount_vnd < 0
