import random
from pathlib import Path

from datetime import date

from constants import *

from snowflake.snowpark.session import Session

import numpy as np
import pandas as pd
from faker import Faker

import yaml

fake = Faker()

def quick_conver_to_str(col: str):
    "Convenience function to map all Pandas columns to strings before ingestion on to Snowflake, without needing to copy+paste a bunch of lambdas."
    new_col = str(col)
    return new_col


def import_snowflake_creds(creds_file_path = str | Path, config_name_creds = str) -> dict:

    with open(creds_file_path, "r") as creds_open:
        creds = yaml.safe_load(creds_open)['default'][config_name_creds]
    
    return creds

def generate_snowflake_session(creds: dict) -> Session:
    sf_session = Session.builder.configs(creds).create()
    return sf_session 



def generate_order_lines_df(
    prod_history_table: pd.DataFrame,
    sku_prob_table: pd.DataFrame,
    start_date: date, 
    end_date: date, 
    n_orders: int, 
    lines_per_order: list[int],
    line_probs: list[float]
) -> pd.DataFrame:

    """
    This function creates the simulated transactions and their constituent line items to craft a transaction history table to then be uploaded to _Snowflake_.

    I elected to make this a local function instead of a Stored Procedure on Snowflake due to how expensive this function is at scale to create tens, or hundreds-of-thousands of lines.

    It takes the product history information we created with the `generate_products_df` Stored Procedure, as well as the SKU weights generated from `generate_sku_probability_df` Stored Procedure on to create the corresponding transaction and line items.

    Args:
        prod_history_table: A `pd.DataFrame` containing the product history information.
        sku_prob_table: A `pd.DataFrame` containing individual SKU probabilities.
        start_date: The start date of the transaction window to be created.
        end_date: The end date of the transaction window to be created.
        n_orders: The amount of transactions to be created.
        lines_per_order: A `list` containing the potential values of how many line items will be created per transaction.
        line_probs: A `list` of the same length as `lines_per_order` that corresponds to each line item count's probability of being instantiated.

    Returns:
        order_lines_df: A `pd.DataFrame` of the simulated transaction history table and each transaction's constituent line items. This `DF` can then be uploaded to _Snowflake_.
    """
    
    product_lookup = {
        sku: history.sort_values("EFFECTIVE_DATE")
        for sku, history in prod_history_table.groupby("SKU")
    }

    all_skus = sku_prob_table['SKU']
    sku_probs = sku_prob_table['PROBABILITY']
    
    order_lines = []

    for order_id in range(1, n_orders + 1):

        transaction_timestamp = fake.date_time_between(
            start_date=start_date,
            end_date=end_date
        )

        customer_id = random.randint(1, 20_000)

        line_count = np.random.choice(
            lines_per_order,
            p=line_probs
        )

        used_skus = set()


        for line_number in range(1, line_count + 1):

            while True:

                sku = np.random.choice(all_skus, p = sku_probs)

                if sku in used_skus:
                    continue

                random_prob = random.random()

                sku_prob = sku_prob_table[sku_prob_table['SKU'] == sku]['PROBABILITY'].values[0]

                if random_prob > sku_prob:
                    continue

                history = product_lookup[sku]

                history = history[
                    pd.to_datetime(history["EFFECTIVE_DATE"]) <= transaction_timestamp
                ]

                if history.empty:
                    continue

                product = history.iloc[-1] # Grab most recent version of the product in its history.
                used_skus.add(sku)
                break

            price = product.CURRENT_PRICE_CAD

            expected_units = max(
                1,
                30 / np.sqrt(price)
            )

            units_sold = max(
                1,
                int(
                    np.random.gamma(
                        shape=2,
                        scale=expected_units / 2
                    )
                )
            )

            sales_amount = round(
                units_sold * price,
                2
            )

            order_lines.append({
                "order_id": order_id,
                "line_number": line_number,
                "customer_id": customer_id,
                "transaction_timestamp": transaction_timestamp,
                "sku": sku,
                "units_sold": units_sold,
                "unit_price_cad": price,
                "sales_amount_cad": sales_amount
            })

    order_lines_df = pd.DataFrame(order_lines)

    order_lines_df.columns = [col.upper() for col in order_lines_df.columns]

    order_lines_df['TRANSACTION_TIMESTAMP'] = pd.to_datetime(order_lines_df['TRANSACTION_TIMESTAMP']).dt.strftime('%Y-%m-%d %H:%M:%S')

    order_lines_df = order_lines_df.map(quick_conver_to_str)

    return order_lines_df









def generate_order_header_df(order_lines: pd.DataFrame) -> pd.DataFrame:

    """"
    This function simply takes the `ORDER LINES` table created from `generate_order_lines_df` and aggregates it from line-item level to order/transaction level.

    Args:
        order_lines: A `pd.DataFrame` containing the transaction history items.

    Returns:
        orders_df: A `pd.DataFrame` containing the transaction-level summary.
    """

    orders_df = (
        order_lines
        .groupby(
            [
                "order_id",
                "customer_id",
                "transaction_timestamp"
            ],
            as_index=False
        )
        .agg(
            order_total_cad=("sales_amount_cad", "sum"),
            total_units=("units_sold", "sum"),
            line_count=("line_number", "count")
        )
    )

    orders_df = orders_df.map(quick_conver_to_str)

    return orders_df



def calculate_loyalty_tier(spend):

    "Generates a customer loyalty tier based off their total spend level."

    if spend >= 5000:
        return "Platinum"

    elif spend >= 2500:
        return "Gold"

    elif spend >= 1000:
        return "Silver"

    else:
        return "Bronze"



def calculate_segment(avg_order_value, frequency):

    "Generates a customer segment based off their Average Order Value (AOV) and transaction frequency."

    if frequency >= 20 and avg_order_value >= 250:
        return "Technology Enthusiast"

    elif avg_order_value >= 500:
        return "Premium Customer"

    elif avg_order_value < 100:
        return "Price Sensitive"

    else:
        return "Occasional Shopper"



def generate_customer_master(n_customers: int, provinces: list[str], acquisition_channels: list[str], cities: list[str]):

    """
    Generates a `pd.DataFrame` containing a single fictional/simulated customer per line, containing various demographic information that is also simulated via `Faker`.
    """

    customers = []

    for customer_id in range(1, n_customers + 1):

        province = random.choice(provinces)

        customers.append(
            {
                "CUSTOMER_ID": customer_id,

                # Stable
                "FIRST_NAME": fake.first_name(),
                "LAST_NAME": fake.last_name(),
                "BIRTH_DATE": fake.date_of_birth(
                    minimum_age=18,
                    maximum_age=80
                ),

                "ACQUISITION_CHANNEL": random.choice(
                    acquisition_channels
                ),

                # Current attributes
                "PROVINCE": province,

                "CITY": random.choice(
                    cities[province]
                ),

                "ADDRESS": fake.street_address(),

                "EMAIL": fake.email(),

                "MARKETING_EMAIL_OPT_IN": random.choice(
                    [True, False]
                )
            }
        )


    customers_df = pd.DataFrame(customers)

    customers_df = customers_df.map(quick_conver_to_str)

    return customers_df


def prepare_customer_order_data(order_lines_df: pd.DataFrame, timestamp_col: str, sales_col: str, group_cols = list[str]) -> pd.DataFrame:

    "Aggregates transactional information up to customer-level, to then be used in loyalty and customer segment determination via `calculate_loyalty_tier` and `calculate_segment`, respectively."

    order_lines_df[timestamp_col] = pd.to_datetime(order_lines_df[timestamp_col])

    # Necessary since all cols coming in should be strings due to occasional ingestion issues with Snowflake.
    order_lines_df[sales_col] = order_lines_df[sales_col].apply(lambda col: float(col))


    customer_orders = (
        order_lines_df
        .groupby(
            group_cols,
            as_index=False
        )
        .agg(
            order_value=(
                "SALES_AMOUNT_CAD",
                "sum"
            )
        )
        .sort_values(group_cols)
    )

    return customer_orders


def generate_customer_history(customers_df: pd.DataFrame, customer_orders: pd.DataFrame) -> pd.DataFrame:

    """
    Generates a full _history_ of information by customer _over time_.

    Certain details are fixed (e.g. name, birth date), whilst some fields are slowly-changing (e.g. address, email) to then be used in a SCD2 model later in dbt.

    The temporal dimension is captured by the simulated `EFFECTIVE_DATE` column.

    This generated table will then be uploaded to _Snowflake_ so we can generate a SCD2 transformation.

    Args:
        customers_df: A `pd.DataFrame` where each line is unique per-customer, and contains their associated demographic information.

    Returns:
        customer_history_df: A `pd.DataFrame` containing the full customer history over time.
    """

    customer_history = []


    for _, customer in customers_df.iterrows():

        customer_id = customer["CUSTOMER_ID"]

        history = customer_orders[customer_orders["CUSTOMER_ID"] == customer_id]


        # -----------------------------------------------------------
        # If customer has never purchased
        # -----------------------------------------------------------

        if history.empty:

            customer_history.append(
                {
                    **customer.to_dict(),
                    "EFFECTIVE_DATE": START_DATE,
                    "LOYALTY_TIER": "Bronze",
                    "CUSTOMER_SEGMENT": "Occasional Shopper"
                }
            )

            continue


        cumulative_spend = 0
        orders = 0

        current_customer = customer.to_dict()

        previous_state = None


        for _, order in history.iterrows():

            cumulative_spend += order["order_value"]
            orders += 1


            loyalty_tier = calculate_loyalty_tier(
                cumulative_spend
            )


            avg_order_value = (
                cumulative_spend / orders
            )


            segment = calculate_segment(
                avg_order_value,
                orders
            )


            #
            # Slowly changing attributes
            #

            new_state = {
                **current_customer,

                "LOYALTY_TIER": loyalty_tier,

                "CUSTOMER_SEGMENT": segment
            }


            #
            # Only create a new history row when
            # something actually changes
            #

            if (
                previous_state is None
                or previous_state != new_state
            ):

                new_state["EFFECTIVE_DATE"] = (
                    order["TRANSACTION_TIMESTAMP"]
                )

                customer_history.append(
                    new_state
                )

                previous_state = new_state.copy()


            #
            # Occasional address/email changes
            #

            if np.random.random() < 0.03:

                current_customer["PROVINCE"] = (
                    random.choice(PROVINCES)
                )

                current_customer["CITY"] = random.choice(
                    CITIES[
                        current_customer["PROVINCE"]
                    ]
                )

                current_customer["ADDRESS"] = (
                    fake.street_address()
                )


            if np.random.random() < 0.02:

                current_customer["EMAIL"] = (
                    fake.email()
                )


            if np.random.random() < 0.01:

                current_customer[
                    "MARKETING_EMAIL_OPT_IN"
                ] = not current_customer[
                    "MARKETING_EMAIL_OPT_IN"
                ]
    
    customer_history_df = pd.DataFrame(customer_history)

    group_by_cols = list(customer_history_df.columns)

    group_by_cols.remove('EFFECTIVE_DATE')

    # The generator for some reason will produce rows that are completely identical, except for `EFFECTIVE_DATE`, which shouldn't happen.
    # For now, a unique `EFFECTIVE_DATE` will be produced for any combination of the other columns.
    customer_history_df = customer_history_df.groupby(group_by_cols, as_index=False).agg({'EFFECTIVE_DATE': 'min'})

    customer_history_df = customer_history_df.map(quick_conver_to_str)

    return customer_history_df