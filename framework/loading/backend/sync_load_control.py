# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {"name": "synapse_pyspark"},
# META   "dependencies": {
# META     "lakehouse": {"default_lakehouse": "{{FABRIC_LH_FRAMEWORK_ID}}", "default_lakehouse_name": "lh_framework", "default_lakehouse_workspace_id": "{{FABRIC_WS_ID}}",
# META       "known_lakehouses": [{"id": "{{FABRIC_LH_FRAMEWORK_ID}}"}]}
# META   }
# META }

# CELL ********************

# seed (Files/metadata/load_control.csv, versioned in Git) -> metadata.load_control; status columns are kept,
# rows that left the seed are deactivated, never deleted (their history stays in metadata.load_run_log)

from delta.tables import DeltaTable
from pyspark.sql import functions as F

seed = (spark.read.option("header", True).option("escape", '"').option("multiLine", True).csv("Files/metadata/load_control.csv")
    .select(F.concat_ws(".", "target_layer", "target_schema", "target_table").alias("load_id"),
            "target_layer", "target_schema", "target_table", "domain", "source_system", "source_object",
            "connection_id", "source_database", "load_method", "source_query", "key_columns",
            F.col("load_sequence").cast("int").alias("load_sequence"), F.col("load_weight").cast("bigint").alias("load_weight"),
            (F.col("is_active") == "1").alias("is_active"), "notes"))

spark.sql("CREATE SCHEMA IF NOT EXISTS metadata")
spark.sql("""
    CREATE TABLE IF NOT EXISTS metadata.load_run_log (
        batch_id STRING, load_id STRING, status STRING, started_at TIMESTAMP, ended_at TIMESTAMP,
        row_count BIGINT, error STRING)""")

if not spark.catalog.tableExists("metadata.load_control"):
    (seed.withColumn("last_status", F.lit(None).cast("string"))
        .withColumn("last_batch_id", F.lit(None).cast("string"))
        .withColumn("last_started_at", F.lit(None).cast("timestamp"))
        .withColumn("last_ended_at", F.lit(None).cast("timestamp"))
        .withColumn("last_row_count", F.lit(None).cast("bigint"))
        .withColumn("last_error", F.lit(None).cast("string"))
        .write.saveAsTable("metadata.load_control"))
else:
    current = spark.table("metadata.load_control").columns
    for field in seed.schema.fields:  # seed columns added after the table was created
        if field.name not in current:
            spark.sql(f"ALTER TABLE metadata.load_control ADD COLUMNS ({field.name} {field.dataType.simpleString()})")
    definition = {c: f"s.{c}" for c in seed.columns if c != "load_id"}
    (DeltaTable.forName(spark, "metadata.load_control").alias("t")
        .merge(seed.alias("s"), "t.load_id = s.load_id")
        .whenMatchedUpdate(set=definition)
        .whenNotMatchedInsert(values={"load_id": "s.load_id"} | definition)
        .whenNotMatchedBySourceUpdate(set={"is_active": "false"})
        .execute())

spark.table("metadata.load_control").groupBy("target_layer", "is_active").count().orderBy("target_layer", "is_active").show()
