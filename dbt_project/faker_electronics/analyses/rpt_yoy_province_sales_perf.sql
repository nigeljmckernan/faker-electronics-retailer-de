

with province_sales_ty_cte as (
    select 
        province
        , sum(sales_amount_cad) as province_sales
    from {{ref('fct_transaction_history')}} trx
    join {{ref('dim_customer_history')}} cust
        on trx.customer_key = cust.customer_key
        and trx.transaction_date between cust.effective_start_date and cust.effective_end_date
    where
        transaction_date between '2025-08-01' and '2026-07-31'
    group by province
    having 
        province_sales > 0
),

province_sales_ly_cte as (
    select 
        province
        , sum(sales_amount_cad) as province_sales
    from {{ref('fct_transaction_history')}} trx
    join {{ref('dim_customer_history')}} cust
        on trx.customer_key = cust.customer_key
        and trx.transaction_date between cust.effective_start_date and cust.effective_end_date
    where
        transaction_date between '2024-08-01' and '2025-07-31'
    group by province
    having 
        province_sales > 0
),

union_sales_cte as (
    select 
        *
        , 'TY' as sales_period
    from province_sales_ty_cte
    union all
    select 
        *
        , 'LY' as sales_period
    from province_sales_ly_cte
),

pivot_sales_cte as (
    select 
        province
        , max(case when sales_period = 'TY' then province_sales else 0 end) as ty_sales
        , max(case when sales_period = 'LY' then province_sales else 0 end) as ly_sales
    from union_sales_cte
    group by province
),

compute_diffs_cte as (
    select
        *
        , div0(ty_sales - ly_sales, ly_sales) as sales_perf_diff
    from pivot_sales_cte
)


select *
from compute_diffs_cte