# Official docs go here (git-ignored)

Put the docs for the versions you use at work in this folder, then run
`python -m da_agents.rag.ingest`. Markdown or rst sources index best.

Sources (clone only the docs folders, with sparse checkout):

```powershell
# Airflow docs (rst)
git clone --depth 1 --filter=blob:none --sparse https://github.com/apache/airflow.git airflow-src
cd airflow-src; git sparse-checkout set airflow-core/docs providers/amazon/docs; cd ..

# Spark docs (markdown)
git clone --depth 1 --filter=blob:none --sparse https://github.com/apache/spark.git spark-src
cd spark-src; git sparse-checkout set docs; cd ..

# Iceberg docs (markdown)
git clone --depth 1 --filter=blob:none --sparse https://github.com/apache/iceberg.git iceberg-src
cd iceberg-src; git sparse-checkout set docs; cd ..
```

AWS docs: save the pages you need (Glue, EMR, Athena, S3, Redshift, Lake
Formation) as .md or .txt. Your own notes and company standards (if policy
allows) go in `knowledge/notes/`.
