with final_cte as (
    select 
        transaction_line_key
        , transaction_key
        , trx.customer_key
        , province
        , acquisition_channel
        , transaction_timestamp
        , transaction_date
        , trx.product_key
        , replace(prod_department, '&', 'AND') as prod_department
        , prod_color
        , units_sold
        , sales_amount_cad
    from {{ref('stg_transaction_history_cleaned')}} trx
    left join {{ref('dim_customer_history')}} cust
        on trx.customer_key = cust.customer_key
        and trx.transaction_date between cust.effective_start_date and cust.effective_end_date
    left join {{ref('dim_product_history')}} prod
        on trx.product_key = prod.product_key
        and trx.transaction_date between prod.effective_start_date and prod.effective_end_date
)


select * from final_cte
