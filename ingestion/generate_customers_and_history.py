from constants import *
from local_sprocs import import_snowflake_creds, generate_snowflake_session, generate_customer_master, generate_customer_history, prepare_customer_order_data


sf_creds = import_snowflake_creds(SNOWFLAKE_CREDS_PATH, 'faker_electronics_lnd')

sf_session = generate_snowflake_session(sf_creds)

order_lines_df = sf_session.table('ORDER_LINES').to_pandas()


customers_master_df = generate_customer_master(N_CUSTOMERS, PROVINCES, ACQUISITION_CHANNELS, CITIES)

customer_orders_df = prepare_customer_order_data(order_lines_df, 'TRANSACTION_TIMESTAMP', 'SALES_AMOUNT_CAD', ['CUSTOMER_ID', 'TRANSACTION_TIMESTAMP'])

customer_history_df = generate_customer_history(customers_master_df, customer_orders_df)

customer_history_remote = sf_session.write_pandas(customer_history_df, 'CUSTOMER_HISTORY', auto_create_table=True, overwrite=True, table_type='')