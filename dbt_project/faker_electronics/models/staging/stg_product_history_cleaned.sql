with final_cte as (
    select
        {{dbt_utils.generate_surrogate_key(['sku'])}} as product_key
        , {{dbt_utils.generate_surrogate_key(['sku', 'effective_date'])}} as product_date_key
        , {{trim_upper_strings('sku')}} as sku
        , {{dbt_utils.generate_surrogate_key(['effective_date'])}} as date_key
        , to_date(effective_date) as effective_date
        , {{trim_upper_strings('department')}} as prod_department
        , {{trim_upper_strings('sub_department')}} as prod_sub_department
        , {{trim_upper_strings('brand')}} as prod_brand
        , {{replace_space_with_underscore(trim_upper_strings('description'))}} as prod_name
        , {{trim_upper_strings('color')}} as prod_color
        , weight_g::int as weight_grams
        , vendor_cost_cad::decimal(10, 2) as vendor_cost_cad
        , current_price_cad::decimal(10, 2) as current_price_cad
        , sku_popularity::decimal(10, 5) as sku_popularity
    from {{source('faker_lnd', 'product_history')}}
)

select *
from final_cte
