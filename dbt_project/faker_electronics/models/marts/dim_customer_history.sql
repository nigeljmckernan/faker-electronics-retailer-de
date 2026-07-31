-- This model is an SCD-2 of the customer history data.
-- I am deliberately not using `dbt snapshot`, as dbt snapshots only capture incremental changes from when the first snapshot is _created_, and not from the actual historical data.


-- I understand this is a somewhat naive appraoch to a SCD-2, especially the possibility of multiple records across the same combination of customer_key and effective_date, but it works for this use case.
-- A more robust approach would be to use a some sort of merge statement along with more robust checks of data integrity in additional CTE's.

with previous_history_cte as (
    select *
    from {{ref('stg_customer_history_cleaned')}}
),

sc2_cte as (
    select 
        * exclude (effective_date)
        , effective_date as effective_start_date
        , dateadd(day, -1, lead(effective_date, 1, to_date('3000-01-01')) over (partition by customer_key order by effective_date asc)) as effective_end_date
    from previous_history_cte
)


select *
from sc2_cte
order by customer_id, effective_start_date desc