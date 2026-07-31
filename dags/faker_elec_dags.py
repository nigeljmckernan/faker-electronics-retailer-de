from cosmos.profiles import SnowflakePrivateKeyFilePemProfileMapping
from cosmos import ProjectConfig, ProfileConfig, DbtTaskGroup, ExecutionConfig
from airflow.providers.standard.operators.bash import BashOperator
from airflow import DAG
from datetime import datetime
import os


AIRFLOW_HOME = os.getenv("AIRFLOW_HOME")

DBT_HOME_PATH = AIRFLOW_HOME + '/dbt_project/faker_electronics'

project_conf = ProjectConfig(
    dbt_project_path=DBT_HOME_PATH,
    install_dbt_deps=True,
    copy_dbt_packages=True
)

execution_config = ExecutionConfig(
    dbt_executable_path=f"{AIRFLOW_HOME}/dbt_venv/bin/dbt"
)

dev_profile_conf = ProfileConfig(
    profile_name="faker_electronics_retailer_de",
    target_name="dev",
    profiles_yml_filepath=(DBT_HOME_PATH + "/profiles.yml")
)

with DAG(
    dag_id="faker_elec_dag",
    schedule="@daily",
    start_date=datetime(2025, 1, 1),
    catchup=False,
) as faker_elec_dag:

    ingest_generate_products = BashOperator(
        task_id="ingest_generate_products",
        bash_command=f"cd {AIRFLOW_HOME} && python ingestion/snowflake_sprocs.py",
    )

    ingest_generate_orders = BashOperator(
        task_id="ingest_generate_orders",
        bash_command=f"cd {AIRFLOW_HOME} && python ingestion/generate_orders.py",
    )

    ingest_generate_customers = BashOperator(
        task_id="ingest_generate_customers",
        bash_command=f"cd {AIRFLOW_HOME} && python ingestion/generate_customers_and_history.py",
    )

    snowflake_dbt = DbtTaskGroup(
        group_id="snowflake_dbt",
        project_config=project_conf,
        profile_config=dev_profile_conf,
        execution_config=execution_config
    )

    ingest_generate_products >> ingest_generate_orders >> ingest_generate_customers >> snowflake_dbt