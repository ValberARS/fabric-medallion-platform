"""Smoke test of copy_sql_server_to_lakehouse: one table per source connection into lh_bronze."""
import base64, csv, json, os, subprocess, time, requests
from dotenv import load_dotenv

load_dotenv()
api, ws = os.environ["FABRIC_API_BASE"], os.environ["FABRIC_WS_ID"]
token = subprocess.run("az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv",
                       shell=True, capture_output=True, text=True).stdout.strip()
h = {"Authorization": f"Bearer {token}"}
pipeline = {i["displayName"]: i["id"] for i in requests.get(f"{api}/workspaces/{ws}/dataPipelines", headers=h).json()["value"]}["copy_sql_server_to_lakehouse"]

r = requests.post(f"{api}/workspaces/{ws}/items/{pipeline}/getDefinition", headers=h)
while r.status_code == 202:
    time.sleep(2)
    r = requests.get(r.headers["Location"] + "/result", headers=h) if requests.get(r.headers["Location"], headers=h).json()["status"] == "Succeeded" else r
content = json.loads(base64.b64decode(r.json()["definition"]["parts"][0]["payload"]))
print("definition params:", list(content["properties"]["parameters"]))

control = {f"{c['target_schema']}.{c['target_table']}": c for c in csv.DictReader(open("framework/metadata/load_control.csv", encoding="utf-8"))}
conn = {"adventureworks": ("FABRIC_CONN_ADVENTUREWORKS_ID", "AdventureWorks2022"), "contoso": ("FABRIC_CONN_CONTOSO_ID", "ContosoV2")}
results = {}
for key in ["adventureworks.sales_order_header", "contoso.store"]:
    c = control[key]
    env, db = conn[c["source_system"]]
    params = {"connection_id": os.environ[env], "source_database": db, "source_query": c["source_query"],
              "sink_lakehouse_id": os.environ["FABRIC_LH_BRONZE_ID"], "sink_schema": c["target_schema"], "sink_table": c["target_table"]}
    job = requests.post(f"{api}/workspaces/{ws}/items/{pipeline}/jobs/instances?jobType=Pipeline", headers=h,
                        json={"executionData": {"parameters": params}})
    started = time.time()
    while (run := requests.get(job.headers["Location"], headers=h).json())["status"] in ("NotStarted", "InProgress"):
        time.sleep(10)
    results[key] = {"status": run["status"], "seconds": round(time.time() - started), "expected_rows": c["load_weight"],
                    "failure": run.get("failureReason")}
    print(key, results[key])
json.dump(results, open("framework/experiments/bronze_smoke/result.json", "w"), indent=2)
