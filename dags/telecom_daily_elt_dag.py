"""Airflow DAG blueprint (Infrastructure V3) for daily Telecom ELT + dbt + ML scoring.

Note: Kept lightweight and ready for an Airflow container when hardware budget allows.
"""

from datetime import datetime, timedelta

try:
    from airflow import DAG
    from airflow.operators.bash import BashOperator
except ImportError:  # Allows importing/linting outside an Airflow image
    DAG = None
    BashOperator = None


if DAG is not None:
    default_args = {
        "owner": "telecom_de",
        "depends_on_past": False,
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    }

    with DAG(
        dag_id="telecom_daily_platform_pipeline",
        default_args=default_args,
        description="Daily incremental ELT -> dbt Gold -> Parquet export -> ML scoring",
        schedule="0 2 * * *",
        start_date=datetime(2026, 10, 1),
        catchup=False,
        tags=["telecom", "elt", "dbt", "ml"],
    ) as dag:
        elt_task = BashOperator(
            task_id="run_bronze_to_silver_elt",
            bash_command="python scripts/utilities/run_pipeline.py --mode incremental",
        )
        dbt_run = BashOperator(
            task_id="run_dbt_models",
            bash_command="dbt run --project-dir dbt --profiles-dir dbt",
        )
        dbt_test = BashOperator(
            task_id="run_dbt_tests",
            bash_command="dbt test --project-dir dbt --profiles-dir dbt",
        )
        export_parquet = BashOperator(
            task_id="export_parquet_lakehouse",
            bash_command="python scripts/utilities/export_lakehouse.py",
        )
        ml_pipeline = BashOperator(
            task_id="run_ml_scoring",
            bash_command="python scripts/utilities/run_ml_pipeline.py",
        )

        elt_task >> dbt_run >> dbt_test >> export_parquet >> ml_pipeline
