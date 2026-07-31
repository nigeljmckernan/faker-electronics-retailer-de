select * exclude (effective_start_date, effective_end_date, customer_date_key)
from {{ref('dim_customer_history')}}
where effective_end_date = to_date('2999-12-31')