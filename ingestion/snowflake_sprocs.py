# This file is separated out from `local_sprocs.py` as these functions are cheaper in relative terms to be computed and run locally, than on Snowflake as Stored Procedures, as this is just a personal portfolio project and not a production-ready project.
# It also gives me an opportunity throughout this portfolio project to demonstrate that I can create both remote-based Snowflake Stored Procedures via Snowpark, as well as local UDF's that then upload this data to Snowflake
# The SPROC's and their calls are also _ONLY_ called in this file, as when attempting to import these functions out into separate files, the uploads to Snowflake stages fail as the stages are expecting the host file importing the function to be present on the stage as well.
# This issue does not occur with locally-running UDF's, as with the ones in `local_sprocs.py`.



import random
from pathlib import Path

from datetime import date

from constants import *

import numpy as np
import pandas as pd
from faker import Faker

from snowflake.snowpark.session import Session
from snowflake.snowpark import functions as F
from snowflake.snowpark import types as T
from snowflake.snowpark.window import Window
from snowflake.snowpark.dataframe import DataFrame as SnowparkDataFrame

import yaml

fake = Faker()

def import_snowflake_creds(creds_file_path = str | Path, config_name_creds = str) -> dict:

    with open(creds_file_path, "r") as creds_open:
        creds = yaml.safe_load(creds_open)['default'][config_name_creds]
    
    return creds

def generate_snowflake_session(creds: dict) -> Session:
    sf_session = Session.builder.configs(creds).create()
    return sf_session 

sf_creds = import_snowflake_creds(SNOWFLAKE_CREDS_PATH, "faker_electronics_lnd")

sf_session = generate_snowflake_session(sf_creds)


##########################################
# PRODUCT GENERATION
##########################################

def generate_product(department: str, sub_department: str, brand: str) -> tuple[str, int]:

    if department == "Computers": 
        sub_department = random.choice(["Laptops", "Desktops", "Monitors", "Accessories"])
    elif department == "Audio": 
        sub_department = random.choice(["Headphones", "Speakers", "Soundbars"])
    elif department == "TV & Home Theatre": 
        sub_department = random.choice(["Televisions", "Streaming Devices", "Projectors"])
    elif department == "Mobile": 
        sub_department = random.choice(["Smartphones", "Tablets", "Wearables"])
    elif department == "Gaming": 
        sub_department = random.choice(["Consoles", "Games", "Controllers"])

    if sub_department == "Laptops":
        description = f"{brand} {random.choice([14,15,16])}\" Laptop"
        weight = random.randint(1200, 2400)

    elif sub_department == "Smartphones":
        description = f"{brand} Smartphone"
        weight = random.randint(150, 250)

    elif sub_department == "Headphones":
        description = f"{brand} Wireless Headphones"
        weight = random.randint(180, 350)

    elif sub_department == "Televisions":
        description = f"{brand} {random.choice([55,65,75])}\" 4K TV"
        weight = random.randint(9000, 30000)

    else:
        description = f"{brand} {sub_department}"
        weight = random.randint(300, 6000)

    return description, weight


@F.sproc(
    session = sf_session,
    is_permanent=True,
    replace = True,
    name = "generate_products_df",
    stage_location = '@stg_faker_raw',
    packages = [
        'numpy',
        'snowflake-snowpark-python',
        'pandas',
        'pyarrow'
    ]
)
def generate_products_df(
    sf_session: Session,
    n_products: int, 
    departments: dict[str, list[str]], 
    colours: list[str], 
    brands: list[str], 
    min_versions: int, 
    max_versions: int
) -> SnowparkDataFrame:

    """
    This Stored Procedure creates a table containing fictional product information for our fake electronics retailer that changes over time.

    This product information table is then used to generate the `ORDER LINES` table that will have our historical transaction information.

    For now, prices and vendor costs are completely random/exogenous regardless of product type or department. A more realistic iteration would have price be an endogenous component based off what type of product department (and other information).

    Args:
        n_products: The total number of products to generate. This count does _NOT_ include different versions of the same product.
        departments: A `dict` whereby the keys are product department names, and the values are `list`s of corresponding sub-departments.
        colours: A `list` of possible colours the products could be.
        brands: A `list` of fictional manufacturers of the products.
        min_versions: The minimum amount of versions a single product can iterate through.
        max_verssions: The maximum amount of versions a single product can iterate through.

    Returns:
        product_history_df_remote: A remote _Snowflake_ table containing the freshly-generated product information.
    """

    product_records = []

    for i in range(1, n_products + 1):

        sku = f"SKU-{i:06d}"

        department = random.choice(list(departments.keys()))
        sub_department = random.choice(departments[department])

        brand = random.choice(brands)

        description, weight = generate_product(
            department,
            sub_department,
            brand
        )

        base_cost = round(random.uniform(20, 1500), 2)

        versions = random.randint(
            min_versions,
            max_versions
        )

        popularity_weight = np.random.lognormal(
            mean=0,
            sigma=1
        )

        current_date = pd.Timestamp("2022-01-01")

        for version in range(versions):

            vendor_cost = round(
                base_cost * np.random.uniform(0.95, 1.10),
                2
            )

            current_price = round(
                vendor_cost * np.random.uniform(1.25, 1.80),
                2
            )

            product_records.append({
                "sku": sku,
                "effective_date": current_date.strftime('%Y-%m-%d'),
                "department": department,
                "sub_department": sub_department,
                "brand": brand,
                "description": description,
                "color": random.choice(colours),
                "weight_g": weight,
                "vendor_cost_cad": vendor_cost,
                "current_price_cad": current_price,
                "sku_popularity": popularity_weight
            })

            current_date += pd.DateOffset(
                days=random.randint(90, 180)
            )

    product_history_df = (
        pd.DataFrame(product_records)
          .sort_values(["sku", "effective_date"])
          .reset_index(drop=True)
    )

    product_history_df.columns = [col.upper() for col in product_history_df.columns]

    product_history_df_remote = sf_session.write_pandas(product_history_df, 'PRODUCT_HISTORY', auto_create_table=True, overwrite = True, table_type = '')

    return product_history_df_remote

product_history_remote = generate_products_df(N_PRODUCTS, DEPARTMENTS, COLORS, BRANDS, MIN_PRODUCT_VERSIONS, MAX_PRODUCT_VERSIONS)

@F.sproc(
    session = sf_session,
    is_permanent=True,
    replace = True,
    name = "generate_sku_probability_df",
    stage_location = '@stg_faker_raw',
    packages = [
        'numpy',
        'snowflake-snowpark-python',
        'pandas',
        'pyarrow'
    ]
)
def generate_sku_probability_df(sf_session: Session, product_history_name: str) -> SnowparkDataFrame:

    """
    This Stored Procedure takes the `PRODUCT HISTORY` table created from `generate_products_df` and calculates the probability of each SKU created being in a single transaction.

    A product's popularity is assumed to be random across all products (but _NOT_ across underlying SKU's).

    The probability of a SKU is then calculated as its individual popularity divided by the sum of all SKU popularity scores.

    This probability is then used in the `ORDER LINES` generation function to dictate whether that individual SKU shows up in a transaction.

    Args:
        product_history_name: The name of the table containing the product history information.

    Returns:
        sku_prob_df_remote: A remote _Snowflake_ table with two columns: the product SKU, and its probability.
    """

    product_history_df = sf_session.table(product_history_name)

    product_history_df = product_history_df.group_by(['sku']).agg(F.mean(F.col('SKU_POPULARITY')).alias('SKU_POPULARITY'))

    sku_probability_df = product_history_df.to_pandas()

    all_skus = sku_probability_df['SKU']

    sku_probs = (sku_probability_df['SKU_POPULARITY'] / sku_probability_df['SKU_POPULARITY'].sum())

    sku_prob_dict = {
        sku: prob for sku, prob in zip(all_skus, sku_probs)
    }

    sku_prob_df = pd.DataFrame(sku_prob_dict.items(), columns=['SKU', 'PROBABILITY'])

    sku_prob_df_remote = sf_session.write_pandas(sku_prob_df, 'SKU_PROBABILITY', auto_create_table=True, overwrite=True, table_type='')
    
    return sku_prob_df_remote

sku_prob_remote = generate_sku_probability_df('PRODUCT_HISTORY')



@F.sproc(
    name = 'BISECT_INPUT_INFO'
    , replace= True
    , is_permanent=True
    , stage_location='@STG_FAKER_RAW'
    , packages = [
        'numpy',
        'snowflake-snowpark-python',
        'pandas',
        'pyarrow'
    ]
)
def bisect_input_info_df(session: Session, history_table_name: str, latest_snapshot_name: str, out_of_date_table_name: str, partition_col: str, timestamp_col: str) -> SnowparkDataFrame:

    """
    The purpose of this Stored Procedure is to bisect the input table into a table containing purely out-of-date information of the input of interest, and another table that contains new information about the existing input.

    This is to simulate the procedure of new information arriving in the database pertaining to a slowly-changing piece of information, so we can then put together an `SCD2` transformation in dbt to track the changing information over time.

    The two intended (separate) inputs for this function are Customer and Product Information.

    Args:
        history_table_name: The name of the table containing all Input history.
        latest_snapshot_name: The name of the table that will be created containing _ONLY_ new Input information.
        out_of_date_table_name: The name of the table that will be created containing _ONLY_ older Input information.
        partition_col: The column that contains the primary input of interest. Either Customer or Product ID, usually.
        timestamp_col: The column containing timestamp information for Window sorting.

    Returns:
        summary_table_query: A summary table collecting the amount of rows from both created tables. For validation.
    """

    count_col = f"{partition_col}_COUNT"
    record_col = f"{partition_col}_RECORD"

    # Full customer history table. Not set up in an SCD2 manner.
    customer_table_remote = session.table(history_table_name)

    # Normally, when writing this sort of query in SQL, I would have preferred to use a `QUALIFY` clause to filter those two created columns inline in the query.
    # However, at the time of writing, the Snowpark Python library does not have a function or class method to use a `QUALIFY` clause directly, instead relying on using `WHERE` on sub-queries/CTE's.

    # Query that _ONLY_ grabs out-of-date customer information.
    out_of_date_query = customer_table_remote.select(
        "*"
        , (F.count("*").over(Window.partition_by(partition_col))).alias(count_col)
        , (F.row_number().over(Window.partition_by(partition_col).order_by(F.col(timestamp_col).desc())).alias(record_col)
    )).filter(
        (F.col(count_col) == F.lit(1)) # Inputs that only have one record in their history.
        | (
            (F.col(count_col) > F.lit(1)) # Together these two lines grab Inputs who have at least 2 records over time, but _NOT_ grabbing the latest snapshot of that information.
            & (F.col(record_col) > F.lit(1))
        )
    ).drop(count_col, record_col)

    out_of_date_query.write.mode('overwrite').save_as_table(out_of_date_table_name)

    out_of_date_table = session.table(out_of_date_table_name)


    # Query that _ONLY_ grabs new customer information.
    latest_snapshot_query = customer_table_remote.select(
        "*"
        , (F.count("*").over(Window.partition_by(partition_col))).alias(count_col)
        , (F.row_number().over(Window.partition_by(partition_col).order_by(F.col(timestamp_col).desc())).alias(record_col)
    )).filter(
        (F.col(count_col) > F.lit(1)) # Inputs that have at least 2 records over their history.
        & (F.col(record_col) == F.lit(1)) # Grabbing _ONLY_ the latest snapshot of that Input information.
    ).drop(count_col, record_col)

    latest_snapshot_query.write.mode('overwrite').save_as_table(latest_snapshot_name)

    latest_snapshot_table = session.table(latest_snapshot_name)

    # `UNION ALL` together the two previously-created tables, `GROUP BY` the record type, and then retrieve the number of records created in both tables.
    summary_table_query = latest_snapshot_table.select("*", F.lit('LATEST_SNAPSHOT').alias('RECORD_TYPE')) \
        .union_all(out_of_date_table.select("*", F.lit('OUT_OF_DATE').alias('RECORD_TYPE'))) \
        .group_by('RECORD_TYPE') \
        .agg(F.count("*").alias("RECORDS_AFFECTED")) \
        .sort(F.col("RECORD_TYPE").desc())

    return summary_table_query


customer_summary_table = bisect_input_info_df('CUSTOMER_HISTORY', 'CUSTOMER_HISTORY_LATEST_SNAPSHOT', 'CUSTOMER_HISTORY_OUT_OF_DATE', 'CUSTOMER_ID', 'EFFECTIVE_DATE')
product_summary_table = bisect_input_info_df('PRODUCT_HISTORY', 'PRODUCT_HISTORY_LATEST_SNAPSHOT', 'PRODUCT_HISTORY_OUT_OF_DATE', 'SKU', 'EFFECTIVE_DATE')


print(product_summary_table.show())
print(customer_summary_table.show())