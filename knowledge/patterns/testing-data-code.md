# Testing data code

## PySpark with pytest
```python
import pytest
from pyspark.sql import SparkSession
from pyspark.testing import assertDataFrameEqual  # Spark 3.5+

@pytest.fixture(scope="session")
def spark():
    s = (SparkSession.builder.master("local[2]")
         .config("spark.sql.shuffle.partitions", "2")
         .config("spark.ui.enabled", "false")
         .getOrCreate())
    yield s
    s.stop()

def test_dedup_keeps_latest(spark):
    df = spark.createDataFrame(
        [(1, "2026-01-01", "a"), (1, "2026-01-02", "b"), (2, "2026-01-01", "c")],
        "order_id int, updated_at string, v string",
    )
    expected = spark.createDataFrame([(1, "2026-01-02", "b"), (2, "2026-01-01", "c")], df.schema)
    assertDataFrameEqual(dedup_latest(df), expected)
```
Keep transforms as pure functions `DataFrame -> DataFrame`: easy to test, no I/O inside.

## Edge cases every transform test should cover
- empty input
- NULLs in keys and in values
- duplicates (exact and same-key)
- boundary timestamps (midnight, time zones, DST)
- schema drift: extra column, missing column, type change
- re-run on same input (idempotency)

## SQL
Prove logic on DuckDB with tiny fixture tables, then transpile with sqlglot to the target dialect.

## AWS
Use `moto` to mock S3/Glue/Athena in unit tests:
```python
import boto3
from moto import mock_aws

@mock_aws
def test_upload():
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket="test")
    upload_report(s3, "test", "k.csv", b"a,b")
    assert s3.get_object(Bucket="test", Key="k.csv")["Body"].read() == b"a,b"
```
Pass the client in (dependency injection) so code is testable.
