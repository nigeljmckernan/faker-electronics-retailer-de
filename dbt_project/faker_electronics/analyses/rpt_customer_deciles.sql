with collect_customer_sales_cte as (
    select 
        customer_key
        , sum(sales_amount_cad) as customer_sales
    from {{ref('fct_transaction_history')}}
    group by customer_key
),

compute_deciles_cte as (
    select
        customer_key
        , customer_sales
        , sum(customer_sales) over (order by customer_sales desc rows between unbounded preceding and current row) as cum_sales
        , div0(sum(customer_sales) over (), 10) as sales_bracket
        , floor(div0(cum_sales, sales_bracket) + 1) as sales_decile
        , ntile(10) over (order by customer_sales desc) as customer_decile
    from collect_customer_sales_cte
)

select * exclude(sales_bracket, cum_sales)
from compute_deciles_cte
order by customer_sales desc