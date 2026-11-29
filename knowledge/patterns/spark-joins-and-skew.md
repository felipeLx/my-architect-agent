# Spark join strategies

## Broadcast hash join
Small side (default threshold `spark.sql.autoBroadcastJoinThreshold` = 10MB) is copied to every executor. No shuffle of the big side. Force with `F.broadcast(df_small)` or hint `/*+ BROADCAST(t) */`. Risk: driver OOM if the "small" side is not small. Not usable for full outer join.

## Sort-merge join
Default for big-big equi-joins. Both sides shuffled by key, sorted, merged. Cost = two shuffles. Bucketing both tables on the join key with the same bucket count removes the shuffle.

## Shuffle hash join
Shuffle both, build hash table on the smaller side per partition. Faster than sort-merge when one side is much smaller per partition but too big to broadcast. Hint `/*+ SHUFFLE_HASH(t) */`.

## Adaptive Query Execution (AQE)
`spark.sql.adaptive.enabled=true` (default since 3.2). At runtime: coalesces small shuffle partitions, switches sort-merge to broadcast when a side turns out small, splits skewed partitions (`spark.sql.adaptive.skewJoin.enabled`). Check it is on before hand-tuning.

# Data skew

Symptom: one task in a stage runs far longer than the median; Spark UI shows one partition with most of the shuffle read.

Diagnose:
```python
df.groupBy("key").count().orderBy(F.desc("count")).show(20)
```

Fixes, in order of preference:
1. AQE skew join (config only).
2. Broadcast the other side if it fits.
3. Filter or handle hot keys separately (e.g. NULL or "unknown" keys often are the skew: filter them out, join the rest, union back).
4. Salting:
```python
SALT = 16
big = big.withColumn("salt", (F.rand() * SALT).cast("int"))
small = small.crossJoin(spark.range(SALT).withColumnRenamed("id", "salt"))
joined = big.join(small, ["key", "salt"]).drop("salt")
```
Salting multiplies the small side by SALT: only use it when the small side is moderate.

# Anti-patterns
- `collect()` / `toPandas()` on large data: pulls everything to the driver.
- Python UDFs where a built-in exists (`F.when`, `F.regexp_extract`, `F.transform`): UDFs serialize every row to Python. If needed, prefer pandas UDFs (Arrow).
- `repartition(1)` before write: single task writes everything. Use `coalesce(n)` with a sensible n.
- `count()` just to log: triggers a full job.
- Many small files: target 128MB–1GB files; compact with Iceberg `rewrite_data_files` or by repartitioning on the partition column before write.
