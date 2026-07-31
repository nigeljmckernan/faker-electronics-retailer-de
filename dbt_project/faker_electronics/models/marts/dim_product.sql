select * exclude(product_date_key, effective_start_date, effective_end_date, date_key)
from {{ref('dim_product_history')}}
where effective_end_date = to_date('2999-12-31')