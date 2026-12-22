# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {"name": "synapse_pyspark"},
# META   "dependencies": {
# META     "lakehouse": {"default_lakehouse": "{{FABRIC_LH_FRAMEWORK_ID}}", "default_lakehouse_name": "lh_framework", "default_lakehouse_workspace_id": "{{FABRIC_WS_ID}}",
# META       "known_lakehouses": [{"id": "{{FABRIC_LH_FRAMEWORK_ID}}"}, {"id": "{{FABRIC_LH_BRONZE_ID}}"}, {"id": "{{FABRIC_LH_SILVER_ID}}"}, {"id": "{{FABRIC_LH_GOLD_ID}}"}]}
# META   }
# META }

# PARAMETERS CELL ********************

load_id = ""    # <layer>.<schema>.<table>, key of metadata.load_control
batch_id = ""   # set by load_domains; empty for an ad-hoc run

# METADATA ********************

# META {"language": "python", "language_group": "synapse_pyspark"}

# CELL ********************

# one control row: copy -> generic copy pipeline | spark_sql -> versioned SQL into Delta;
# then check the declared key, count the target and append the result to the run log

import json, time, uuid
from datetime import datetime, timezone
import sempy.fabric as fabric
from delta.tables import DeltaTable
from pyspark.sql import Row, functions as F

r = spark.table("metadata.load_control").where(f"load_id = '{load_id.replace(chr(39), '')}'").first()
ad_hoc = not batch_id  # an ad-hoc run updates its own control row; inside a batch, load_domains does it once per wave
batch_id = batch_id or str(uuid.uuid4())
client = fabric.FabricRestClient()
workspace = fabric.get_workspace_id()
lakehouse = fabric.resolve_item_id(f"lh_{r.target_layer}", "Lakehouse")
started_at = datetime.now(timezone.utc)

try:
    if r.load_method == "copy":
        pipeline = fabric.resolve_item_id("copy_sql_server_to_lakehouse", "DataPipeline")
        parameters = {"connection_id": r.connection_id, "source_database": r.source_database, "source_query": r.source_query,
                      "sink_lakehouse_id": lakehouse, "sink_schema": r.target_schema, "sink_table": r.target_table}
        job = client.post(f"v1/workspaces/{workspace}/items/{pipeline}/jobs/instances?jobType=Pipeline",
                          json={"executionData": {"parameters": parameters}})
        while (run := client.get(job.headers["Location"]).json())["status"] in ("NotStarted", "InProgress"):
            time.sleep(15)
        assert run["status"] == "Completed", json.dumps(run.get("failureReason"))

    elif r.load_method == "spark_sql":  # versioned SQL (sql/<layer>/<domain>/<table>.sql) + technical dp_ columns, full overwrite
        df = spark.sql(r.source_query)
        business = [F.coalesce(F.col(c).cast("string"), F.lit("<null>")) for c in df.columns]
        df = (df.withColumn("dp_row_hash", F.sha2(F.concat_ws("||", *business), 256))
                .withColumn("dp_source_system", F.lit(r.source_system))
                .withColumn("dp_batch_id", F.lit(batch_id))
                .withColumn("dp_inserted_ts", F.current_timestamp())
                .withColumn("dp_updated_ts", F.current_timestamp())
                .withColumn("is_deleted", F.lit(False)))
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS lh_{r.target_layer}.{r.target_schema}")
        df.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(f"lh_{r.target_layer}.{r.target_schema}.{r.target_table}")

    path = f"abfss://{workspace}@onelake.dfs.fabric.microsoft.com/{lakehouse}/Tables/{r.target_schema}/{r.target_table}"
    target = spark.read.format("delta").load(path)
    keys = [k for k in (r.key_columns or "").split(",") if k]
    if keys:  # quality gate: the declared key is unique and never null
        duplicated = target.groupBy(*keys).count().where("count > 1").count()
        nulls = target.where(" OR ".join(f"`{k}` IS NULL" for k in keys)).count()
        assert duplicated == 0 and nulls == 0, f"key ({', '.join(keys)}): {duplicated} duplicated, {nulls} null"
    status, row_count, error = "succeeded", target.count(), None

except Exception as e:
    status, row_count, error = "failed", None, str(e)[:2000]

result = Row(batch_id=batch_id, load_id=r.load_id, status=status, started_at=started_at,
             ended_at=datetime.now(timezone.utc), row_count=row_count, error=error)
log = spark.createDataFrame([result], spark.table("metadata.load_run_log").schema)
log.write.mode("append").saveAsTable("metadata.load_run_log")
if ad_hoc:
    (DeltaTable.forName(spark, "metadata.load_control").alias("t")
        .merge(log.alias("l"), "t.load_id = l.load_id")
        .whenMatchedUpdate(set={"last_status": "l.status", "last_batch_id": "l.batch_id", "last_started_at": "l.started_at",
                                "last_ended_at": "l.ended_at", "last_row_count": "l.row_count", "last_error": "l.error"})
        .execute())
print(status, r.load_id, f"rows={row_count}", error or "")
notebookutils.notebook.exit(json.dumps({"load_id": r.load_id, "status": status, "row_count": row_count}))

# METADATA ********************

# META {"language": "python", "language_group": "synapse_pyspark"}
