# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {"name": "synapse_pyspark"},
# META   "dependencies": {
# META     "lakehouse": {"default_lakehouse": "{{FABRIC_LH_FRAMEWORK_ID}}", "default_lakehouse_name": "lh_framework", "default_lakehouse_workspace_id": "{{FABRIC_WS_ID}}",
# META       "known_lakehouses": [{"id": "{{FABRIC_LH_FRAMEWORK_ID}}"}]}
# META   }
# META }

# PARAMETERS CELL ********************

domains = "all"             # CSV of domains or "all"
layers = "all"              # CSV of bronze,silver,gold or "all"
max_parallel = 8            # concurrent load_individual runs
skip_succeeded_since = ""   # ISO timestamp: resume a failed batch, skipping rows that succeeded after it

# METADATA ********************

# META {"language": "python", "language_group": "synapse_pyspark"}

# CELL ********************

# one runMultiple wave of load_individual per load_sequence (heavier first inside a wave);
# after each wave the run log is folded into load_control, and a failed wave stops the later ones

import uuid
from delta.tables import DeltaTable
from pyspark.sql import functions as F

batch_id = str(uuid.uuid4())
rows = spark.table("metadata.load_control").where("is_active")
if domains != "all":
    rows = rows.where(F.col("domain").isin([d.strip() for d in domains.split(",")]))
if layers != "all":
    rows = rows.where(F.col("target_layer").isin([l.strip() for l in layers.split(",")]))
if skip_succeeded_since:
    rows = rows.where(~((F.col("last_status") == "succeeded") & (F.col("last_ended_at") >= F.lit(skip_succeeded_since).cast("timestamp"))))
rows = rows.orderBy("load_sequence", F.desc("load_weight")).collect()
print(f"batch {batch_id}: {len(rows)} loads")

failed = []
for sequence in sorted({r.load_sequence for r in rows}):
    wave = [r for r in rows if r.load_sequence == sequence]
    dag = {"activities": [{"name": r.load_id, "path": "load_individual", "timeoutPerCellInSeconds": 7200,
                           "args": {"load_id": r.load_id, "batch_id": batch_id}} for r in wave],
           "concurrency": int(max_parallel), "timeoutInSeconds": 43200}
    try:
        notebookutils.notebook.runMultiple(dag)
    except Exception as e:  # each child already logged its own outcome; the run log is the source of truth
        print("runMultiple:", str(e)[:300])

    log = spark.table("metadata.load_run_log").where(F.col("batch_id") == batch_id)
    (DeltaTable.forName(spark, "metadata.load_control").alias("t")
        .merge(log.alias("l"), "t.load_id = l.load_id")
        .whenMatchedUpdate(set={"last_status": "l.status", "last_batch_id": "l.batch_id", "last_started_at": "l.started_at",
                                "last_ended_at": "l.ended_at", "last_row_count": "l.row_count", "last_error": "l.error"})
        .execute())
    logged = {l.load_id: l.status for l in log.collect()}
    failed = [r.load_id for r in wave if logged.get(r.load_id) != "succeeded"]
    print(f"wave {sequence}: {len(wave) - len(failed)}/{len(wave)} succeeded")
    if failed:
        break

assert not failed, f"failed (see metadata.load_run_log, batch {batch_id}): {failed}"
