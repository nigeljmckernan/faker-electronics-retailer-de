from constants import *
from local_sprocs import import_snowflake_creds, generate_snowflake_session, generate_order_lines_df


sf_creds = import_snowflake_creds(SNOWFLAKE_CREDS_PATH, 'faker_electronics_lnd')

sf_session = generate_snowflake_session(sf_creds)

product_df = sf_session.table('PRODUCT_HISTORY').to_pandas()

sku_prob_df = sf_session.table('SKU_PROBABILITY').to_pandas()

order_lines_df = generate_order_lines_df(
    product_df,
    sku_prob_df,
    START_DATE,
    END_DATE,
    N_ORDERS,
    LINES_PER_ORDER,
    LINE_PROBABILITIES
)

order_lines_df_remote = sf_session.write_pandas(order_lines_df, 'ORDER_LINES', auto_create_table=True, overwrite=True, table_type='')