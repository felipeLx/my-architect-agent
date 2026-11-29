# Slowly Changing Dimension type 2 (SCD2)

Keep history: each change closes the current row and opens a new one.

Columns: business key, attributes, `valid_from`, `valid_to` (NULL or 9999-12-31 for current), `is_current`, optional `row_hash` of tracked attributes.

## Iceberg / Spark SQL (MERGE INTO)
Standard trick: stage changed rows twice, once with a NULL merge key so they INSERT as new versions, once with the real key so they UPDATE (close) the current version.

```sql
MERGE INTO dim_customer t
USING (
  SELECT s.customer_id AS merge_key, s.* FROM staged s
  UNION ALL
  SELECT NULL AS merge_key, s.* FROM staged s
  JOIN dim_customer d
    ON d.customer_id = s.customer_id AND d.is_current
   AND d.row_hash <> s.row_hash
) src
ON t.customer_id = src.merge_key AND t.is_current
WHEN MATCHED AND t.row_hash <> src.row_hash THEN
  UPDATE SET is_current = false, valid_to = src.load_ts
WHEN NOT MATCHED THEN
  INSERT (customer_id, name, city, row_hash, valid_from, valid_to, is_current)
  VALUES (src.customer_id, src.name, src.city, src.row_hash, src.load_ts, NULL, true);
```

Edge cases to test: new key, unchanged key (no-op), changed key, same key twice in one batch (dedup staged first), re-run of the same batch (must be idempotent).

# Incremental loads

## Watermark (high-water mark)
Store last processed `updated_at`. Next run reads `updated_at > watermark`. Risks: late-arriving rows with older timestamps, clock skew, rows with equal timestamp at the boundary. Mitigate: read `>= watermark - lookback` and dedup on key with MERGE.

## CDC (change data capture)
Source emits insert/update/delete events (Debezium, DMS). Apply in order per key: keep the latest event per key in the batch (`row_number() over (partition by key order by lsn desc) = 1`), then MERGE with `WHEN MATCHED AND op = 'D' THEN DELETE`.

## Idempotency rule
Every task must produce the same result when re-run for the same interval. Use Airflow `data_interval_start/end` as the window, never `now()`. Write with overwrite of the partition or MERGE, never blind append.

# Deduplication with window functions
```sql
SELECT * FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY updated_at DESC, ingest_ts DESC) AS rn
  FROM raw_orders
) WHERE rn = 1
```
Always add a tie-breaker column in ORDER BY, or results are non-deterministic.
