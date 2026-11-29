# Airflow DAG practices

## Parsing
The scheduler re-parses DAG files constantly. Top-level code (DB connections, API calls, reading files, heavy imports) runs every parse. Put it inside tasks.

## Required DAG arguments
- `start_date`: fixed date, never `datetime.now()`.
- `schedule=`: Airflow 3 removed `schedule_interval`. Accepts cron, timedelta, `"@daily"`, assets/datasets, or None.
- `catchup=`: explicit. In Airflow 3 default is False; in 2.x default is True (backfills every missed interval).
- `default_args`: `retries`, `retry_delay`, `owner`.
- `max_active_runs` when runs must not overlap.

## TaskFlow example
```python
from datetime import datetime, timedelta
from airflow.sdk import dag, task  # Airflow 3; in 2.x: from airflow.decorators import dag, task

@dag(
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5), "owner": "data"},
    tags=["sales"],
)
def daily_sales():
    @task
    def extract(data_interval_start=None, data_interval_end=None) -> str:
        # read only this interval -> idempotent
        return f"s3://bucket/raw/sales/dt={data_interval_start:%Y-%m-%d}/"

    @task
    def load(path: str) -> None:
        ...

    load(extract())

daily_sales()
```

## Rules
- Tasks idempotent: same interval -> same result.
- XCom for small metadata (paths, counts), never data frames.
- Secrets in Connections / Secrets Manager backend, never in code.
- Heavy compute runs elsewhere (EMR, Glue, Spark on K8s, Databricks); Airflow orchestrates.
- Use sensors in `mode="reschedule"` or deferrable operators so they don't hold a worker slot.

## DAG integrity test (pytest)
```python
from airflow.models import DagBag

def test_no_import_errors():
    bag = DagBag(dag_folder="dags", include_examples=False)
    assert not bag.import_errors

def test_retries_set():
    bag = DagBag(dag_folder="dags", include_examples=False)
    for dag in bag.dags.values():
        for t in dag.tasks:
            assert t.retries >= 1, f"{dag.dag_id}.{t.task_id} has no retries"
```
