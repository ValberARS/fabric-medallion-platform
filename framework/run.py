"""Run a Fabric notebook or pipeline by name and wait for it.

python framework/run.py notebook sync_load_control
python framework/run.py pipeline run_load_individual load_id=bronze.contoso.store
python framework/run.py pipeline run_load_domains domains=all layers=bronze max_parallel=8
"""
import os, subprocess, sys, time, requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
API, WS = os.environ["FABRIC_API_BASE"], os.environ["FABRIC_WS_ID"]
token = subprocess.run("az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv",
                       shell=True, capture_output=True, text=True).stdout.strip()
H = {"Authorization": f"Bearer {token}"}

kind, name, args = sys.argv[1], sys.argv[2], dict(a.split("=", 1) for a in sys.argv[3:])
item_type, job_type = {"notebook": ("Notebook", "RunNotebook"), "pipeline": ("DataPipeline", "Pipeline")}[kind]
item = next(i for i in requests.get(f"{API}/workspaces/{WS}/items?type={item_type}", headers=H).json()["value"] if i["displayName"] == name)
parameters = ({k: {"value": v, "type": "string"} for k, v in args.items()} if kind == "notebook"
              else {k: int(v) if v.isdigit() else v for k, v in args.items()})
job = requests.post(f"{API}/workspaces/{WS}/items/{item['id']}/jobs/instances?jobType={job_type}", headers=H,
                    json={"executionData": {"parameters": parameters}} if parameters else None)
job.raise_for_status()
started = time.time()
while (run := requests.get(job.headers["Location"], headers=H).json()).get("status", "Unknown") in ("NotStarted", "InProgress", "Unknown"):
    time.sleep(15)  # "Unknown" = transient answer without a status (throttling): keep waiting
    print(f"  {run.get('status') or run} {round(time.time() - started)}s", flush=True)
print(name, run["status"], f"{round(time.time() - started)}s", run.get("failureReason") or "")
sys.exit(run["status"] != "Completed")
