"""Idempotently provision the workspace: folders, lakehouses and the Loading feature
(entry-point pipelines run_load_domains / run_load_individual over Backend notebooks + generic copy pipeline)."""
import base64, json, os, re, subprocess, time, requests
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT.parent / ".env")
API, WS = os.environ["FABRIC_API_BASE"], os.environ["FABRIC_WS_ID"]
token = subprocess.run("az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv",
                       shell=True, capture_output=True, text=True).stdout.strip()
H = {"Authorization": f"Bearer {token}"}


def api(path, method="GET", body=None):
    r = requests.request(method, f"{API}/{path}", headers=H, json=body)
    if r.status_code == 202 and "Location" in r.headers:  # long-running operation: wait, then read its result if it has one
        operation = r.headers["Location"]
        while (state := requests.get(operation, headers=H).json())["status"] in ("NotStarted", "Running"):
            time.sleep(3)
        if state["status"] != "Succeeded":
            raise RuntimeError(f"{method} {path}: {json.dumps(state)[:500]}")
        result = requests.get(f"{operation}/result", headers=H)
        return result.json() if result.status_code == 200 and result.text else {}
    if r.status_code >= 400 and "Object reference" not in r.text:  # Fabric persists pipeline definitions, then answers 400
        raise RuntimeError(f"{method} {path}: {r.status_code} {r.text[:500]}")
    return r.json() if r.text else {}


folders = {f["id"]: f for f in api(f"workspaces/{WS}/folders")["value"]}
paths = {}
for fid, f in folders.items():
    p, cur = f["displayName"], f
    while cur.get("parentFolderId"):
        cur = folders[cur["parentFolderId"]]
        p = f"{cur['displayName']}/{p}"
    paths[p] = fid
for path in ["Medallion", "Metadata-Driven ELT Framework", "Metadata-Driven ELT Framework/Loading",
             "Metadata-Driven ELT Framework/Loading/Backend", "Experiments"]:
    if path not in paths:
        parent, _, name = path.rpartition("/")
        paths[path] = api(f"workspaces/{WS}/folders", "POST", {"displayName": name} | ({"parentFolderId": paths[parent]} if parent else {}))["id"]
    print("folder", path)
ELT, LOADING, BACKEND = (paths[f"Metadata-Driven ELT Framework{s}"] for s in ("", "/Loading", "/Loading/Backend"))


def deploy(kind, name, folder_id, body=None, part=None):
    definition = part and {"definition": {"parts": [{"path": part[0], "payloadType": "InlineBase64",
                                                     "payload": base64.b64encode(part[1].encode()).decode()}]}}
    found = next((i for i in api(f"workspaces/{WS}/items?type={kind}")["value"] if i["displayName"] == name), None)
    if found and definition:  # existing item: new definition; a new item gets it at creation (update right after create is 404)
        api(f"workspaces/{WS}/items/{found['id']}/updateDefinition", "POST", definition)
    if not found:
        api(f"workspaces/{WS}/items", "POST", {"displayName": name, "type": kind, "folderId": folder_id} | (body or {}) | (definition or {}))
    item = found or next(i for i in api(f"workspaces/{WS}/items?type={kind}")["value"] if i["displayName"] == name)
    print(kind, name, item["id"])
    return item["id"]


for name in ("lh_framework", "lh_bronze", "lh_silver", "lh_gold"):
    deploy("Lakehouse", name, ELT if name == "lh_framework" else paths["Medallion"], {"creationPayload": {"enableSchemas": True}})

p = lambda n: {"value": f"@pipeline().parameters.{n}", "type": "Expression"}
copy = {"name": "copy_sql_to_lakehouse", "type": "Copy", "dependsOn": [],
    "policy": {"timeout": "0.12:00:00", "retry": 2, "retryIntervalInSeconds": 60},
    "typeProperties": {
        "source": {"type": "SqlServerSource", "sqlReaderQuery": p("source_query"), "queryTimeout": "02:00:00", "partitionOption": "None",
            "datasetSettings": {"type": "SqlServerTable", "schema": [], "annotations": [], "typeProperties": {"database": p("source_database")},
                "externalReferences": {"connection": p("connection_id")}}},
        "sink": {"type": "LakehouseTableSink", "tableActionOption": "OverwriteSchema", "partitionOption": "None", "applyVOrder": True,
            "datasetSettings": {"type": "LakehouseTable", "schema": [], "annotations": [],
                "connectionSettings": {"name": "sink_lakehouse", "properties": {"type": "Lakehouse", "annotations": [],
                    "typeProperties": {"workspaceId": WS, "artifactId": p("sink_lakehouse_id"), "rootFolder": "Tables"}}},
                "typeProperties": {"schema": p("sink_schema"), "table": p("sink_table")}}},
        "enableStaging": False,
        "translator": {"type": "TabularTranslator", "typeConversion": True,
                       "typeConversionSettings": {"allowDataTruncation": True, "treatBooleanAsNumber": False}}}}
deploy("DataPipeline", "copy_sql_server_to_lakehouse", BACKEND, part=("pipeline-content.json", json.dumps({"properties": {
    "activities": [copy], "parameters": {
        "connection_id": {"type": "String", "defaultValue": os.environ["FABRIC_CONN_ADVENTUREWORKS_ID"]},
        "source_database": {"type": "String", "defaultValue": "AdventureWorks2022"},
        "source_query": {"type": "String", "defaultValue": "SELECT * FROM INFORMATION_SCHEMA.TABLES"},
        "sink_lakehouse_id": {"type": "String", "defaultValue": os.environ["FABRIC_LH_FRAMEWORK_ID"]},
        "sink_schema": {"type": "String", "defaultValue": "inspection"},
        "sink_table": {"type": "String", "defaultValue": "raw_smoke"}}}})))

notebooks = {}
for name in ("sync_load_control", "load_individual", "load_domains"):
    source = re.sub(r"\{\{(\w+)\}\}", lambda m: os.environ[m[1]], (ROOT / "loading" / "backend" / f"{name}.py").read_text())
    notebooks[name] = deploy("Notebook", name, BACKEND, part=("notebook-content.py", source))


def entry_point(name, notebook, parameters):  # entry point = one notebook call; its parameters pass through
    activity = {"name": notebook, "type": "TridentNotebook", "dependsOn": [],
        "policy": {"timeout": "0.12:00:00", "retry": 0, "retryIntervalInSeconds": 30},
        "typeProperties": {"notebookId": notebooks[notebook], "workspaceId": WS,
                           "parameters": {k: {"value": p(k), "type": t} for k, (t, _) in parameters.items()}}}
    deploy("DataPipeline", name, LOADING, part=("pipeline-content.json", json.dumps({"properties": {"activities": [activity],
        "parameters": {k: {"type": "Int" if t == "int" else "String", "defaultValue": v} for k, (t, v) in parameters.items()}}})))


entry_point("run_load_individual", "load_individual", {"load_id": ("string", "")})
entry_point("run_load_domains", "load_domains", {"domains": ("string", "all"), "layers": ("string", "all"),
                                                  "max_parallel": ("int", 8), "skip_succeeded_since": ("string", "")})
