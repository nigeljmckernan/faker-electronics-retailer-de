with final_cte as (
    select
        {{dbt_utils.generate_surrogate_key(['customer_id', 'effective_date'])}} as customer_date_key
        , {{dbt_utils.generate_surrogate_key(['customer_id'])}} as customer_key
        , customer_id
        , to_date(trim(effective_date)) as effective_date
        , trim(upper(first_name)) as first_name
        , trim(upper(last_name)) as last_name
        , to_date(trim(birth_date)) as birth_date
        , trim(upper(province)) as province
        , trim(upper(substr(province, 1, 3))) as province_3
        , trim(upper(city)) as city
        , trim(upper(email)) as email_address
        , trim(upper(replace(acquisition_channel, ' ', '_'))) as acquisition_channel
        , trim(upper(loyalty_tier)) as loyalty_tier
        , 
    from {{ source('faker_lnd', 'customer_history')}}
)
select * from final_cte