with final_cte as (
    select 
        {{dbt_utils.generate_surrogate_key(['order_id', 'line_number'])}} as transaction_line_key
        , {{dbt_utils.generate_surrogate_key(['order_id'])}} as transaction_key
        , {{dbt_utils.generate_surrogate_key(['customer_id'])}} as customer_key
        , order_id
        , line_number
        , customer_id
        , to_timestamp_ntz(transaction_timestamp, 'YYYY-MM-DD HH24:MI:SS') as transaction_timestamp
        , to_date(transaction_timestamp) as transaction_date
        , {{dbt_utils.generate_surrogate_key(['transaction_date'])}} as date_key
        , {{dbt_utils.generate_surrogate_key(['sku'])}} as product_key
        , {{dbt_utils.generate_surrogate_key(['sku', 'transaction_date'])}} as product_date_key
        , trim(sku) as sku
        , units_sold::int as units_sold
        , sales_amount_cad::decimal(10, 2) as sales_amount_cad
    from {{source('faker_lnd', 'order_lines')}}
)


select *
from final_cte