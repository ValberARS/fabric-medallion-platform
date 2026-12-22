"""Verify, on what is deployed in Fabric (not the local files), that every consumer reads the right Gold layer:

- semantic models: Direct Lake on OneLake pointing at lh_gold of this workspace; every partition is a Delta base table of lh_gold
  (not a vw_ view, not another lakehouse); every sourceColumn exists; DAX COUNTROWS per table = SQL COUNT(*) on the Gold table;
- reports: bound to the expected semantic model;
- Fabric app: the deployed connector (rayfin.yml) targets the Commercial Sales model of this workspace;
- Power Platform: the purchase request flow and Code App query the Procurement Budget model of this workspace.

python framework/bi_factory/verify_bindings.py   → framework/experiments/consumer_bindings/result.json
"""
import base64
import json
import os
import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "framework"))
sys.path.insert(0, str(ROOT / "framework" / "bi_factory"))
from sql import API, WS, connect, token  # noqa: E402
import models  # noqa: E402

H = {"Authorization": f"Bearer {token('https://api.fabric.microsoft.com')}"}
PBI = {"Authorization": f"Bearer {token('https://analysis.windows.net/powerbi/api')}"}
LH_GOLD = os.environ["FABRIC_LH_GOLD_ID"]
# report -> model, from the PBIR files the factory writes (definition.pbir keeps a byPath reference to ../<model>.SemanticModel)
EXPECTED_REPORTS = {
    pbir.parent.name[:-len(".Report")]: re.search(r"\.\./(.+)\.SemanticModel", json.loads(pbir.read_text(encoding="utf-8"))["datasetReference"]["byPath"]["path"]).group(1)
    for pbir in (ROOT / "framework" / "bi_factory" / "items").glob("*/*/*.Report/definition.pbir")}
APP_CONFIG = ROOT / "apps" / "commercial-sales-app" / "rayfin" / "rayfin.yml"
# Power Platform consumers that query a model by id through the Power BI connector: (consumer, file, regex capturing workspace and model ids, model)
POWER_PLATFORM = [
    ("purchase request flow", ROOT / "power-platform" / "purchase-requests" / "flows" / "purchase-request-budget-check-and-approval.json",
     r'"groupid":\s*"([0-9a-f-]+)",\s*"datasetid":\s*"([0-9a-f-]+)"', "Procurement Budget"),
    ("purchase request app", ROOT / "power-platform" / "purchase-requests" / "app" / "src" / "lib" / "budget.ts",
     r"WORKSPACE_ID = '([0-9a-f-]+)'[\s\S]*?MODEL_ID = '([0-9a-f-]+)'", "Procurement Budget"),
]
checks = []


def check(area, item, what, ok, detail=""):
    checks.append({"area": area, "item": item, "check": what, "ok": bool(ok), "detail": str(detail)})
    print(f"{'PASS' if ok else 'FAIL'}  {area:<15} {item:<40} {what}{'  · ' + str(detail) if detail else ''}")


def definition(item_id):
    import time
    r = requests.post(f"{API}/workspaces/{WS}/items/{item_id}/getDefinition", headers=H)
    if r.status_code == 202:
        location = r.headers["Location"]
        while requests.get(location, headers=H).json()["status"] in ("NotStarted", "Running"):
            time.sleep(2)
        r = requests.get(f"{location}/result", headers=H)
    r.raise_for_status()
    return {p["path"]: base64.b64decode(p["payload"]).decode("utf-8") for p in r.json()["definition"]["parts"]}


def dax(model_id, query):
    r = requests.post(f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets/{model_id}/executeQueries", headers=PBI,
                      json={"queries": [{"query": query}]}).json()
    return [list(row.values()) for row in r["results"][0]["tables"][0]["rows"]]


items = requests.get(f"{API}/workspaces/{WS}/items", headers=H).json()["value"]
by_name = {(i["type"], i["displayName"]): i["id"] for i in items}
gold = connect("gold")
objects = {(s, t): kind for s, t, kind in gold.execute("SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE FROM INFORMATION_SCHEMA.TABLES").fetchall()}
columns = {}
for s, t, c in gold.execute("SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS").fetchall():
    columns.setdefault((s, t), set()).add(c)

# ---------- semantic models ----------
model_ids = {}
for name in models.MODELS:
    model_id = by_name.get(("SemanticModel", name))
    check("semantic model", name, "deployed in the workspace", model_id, model_id)
    if not model_id:
        continue
    model_ids[name] = model_id
    parts = definition(model_id)
    expressions = parts.get("definition/expressions.tmdl", "")
    urls = re.findall(r'https://onelake\.dfs\.fabric\.microsoft\.com/([0-9a-f-]+)/([0-9a-f-]+)', expressions)
    check("semantic model", name, "Direct Lake source = OneLake lh_gold of this workspace",
          urls and all(w == WS and i == LH_GOLD for w, i in urls), f"{len(urls)} source expression(s)")
    for path, tmdl in sorted(parts.items()):
        if not path.startswith("definition/tables/"):
            continue
        table = path.rsplit("/", 1)[1][:-5]
        partition = re.search(r"partition .+? = entity\s+mode: (\w+)\s+source\s+entityName: (\w+)\s+schemaName: (\w+)\s+expressionSource: '([^']+)'", tmdl)
        if not partition:
            check("semantic model", f"{name} · {table}", "Direct Lake entity partition", False, "no entity partition found")
            continue
        mode, entity, schema, source = partition.groups()
        kind = objects.get((schema, entity))
        check("semantic model", f"{name} · {table}", f"reads {schema}.{entity} ({mode}) as a Gold base table",
              mode == "directLake" and kind == "BASE TABLE" and not entity.startswith("vw_") and "lh_gold" in source, kind or "not found in lh_gold")
        missing = set(re.findall(r"sourceColumn: (\w+)", tmdl)) - columns.get((schema, entity), set())
        check("semantic model", f"{name} · {table}", "every sourceColumn exists in the Gold table", not missing, ", ".join(sorted(missing)))
        rows_model = dax(model_id, f"EVALUATE ROW ( \"rows\", COUNTROWS ( '{table}' ) )")[0][0]
        rows_gold = gold.execute(f"SELECT COUNT_BIG(*) FROM {schema}.{entity}").fetchone()[0]
        check("semantic model", f"{name} · {table}", "rows in the model = rows in Gold (framed on the current Delta version)",
              rows_model == rows_gold, f"{rows_model:,} = {rows_gold:,}")

# ---------- reports ----------
for report, model in EXPECTED_REPORTS.items():
    report_id = by_name.get(("Report", report))
    check("report", report, "deployed in the workspace", report_id, report_id)
    if not report_id:
        continue
    pbir = json.loads(definition(report_id)["definition.pbir"])
    reference = pbir.get("datasetReference", {})
    target = re.search(r"semanticmodelid=([0-9a-f-]+)", json.dumps(reference), re.I)
    bound = target.group(1) if target else None
    check("report", report, f"bound to semantic model '{model}'", bound == model_ids.get(model), bound or json.dumps(reference)[:120])

# ---------- Fabric app ----------
config = APP_CONFIG.read_text(encoding="utf-8")
workspace = re.search(r"workspaceId:\s*([0-9a-f-]+)", config).group(1)
item = re.search(r"itemId:\s*([0-9a-f-]+)", config).group(1)
target = next((n for n, i in model_ids.items() if i == item), None)
check("fabric app", "commercial-sales-app · salesmodel", "connector targets this workspace", workspace == WS, workspace)
check("fabric app", "commercial-sales-app · salesmodel", "connector targets the Commercial Sales model", target == "Commercial Sales", target or item)
app_id = by_name.get(("AppBackend", "commercial-sales-app")) or next((i["id"] for i in items if i["displayName"] == "commercial-sales-app"), None)
check("fabric app", "commercial-sales-app", "app item deployed in the workspace", app_id, app_id)

# ---------- Power Platform (flow and Code App query the model through the Power BI connector) ----------
for consumer, path, pattern, model in POWER_PLATFORM:
    found = re.findall(pattern, path.read_text(encoding="utf-8"))
    check("power platform", consumer, f"queries the '{model}' model of this workspace",
          found and all(w == WS and m == model_ids.get(model) for w, m in found), f"{len(found)} reference(s) in {path.name}")

out = ROOT / "framework" / "experiments" / "consumer_bindings"
out.mkdir(parents=True, exist_ok=True)
(out / "result.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
print(f"\n{sum(c['ok'] for c in checks)}/{len(checks)} checks pass")
sys.exit(0 if all(c["ok"] for c in checks) else 1)
