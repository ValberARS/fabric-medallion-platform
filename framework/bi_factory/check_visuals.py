"""Visual data check: for every visual of every report in items/, run the DAX query its fields imply against the deployed
model and require no error and at least one row. Catches broken field bindings and empty visuals before anyone looks."""
import json, os, subprocess, requests
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT.parents[1] / ".env")
WS = os.environ["FABRIC_WS_ID"]
token = subprocess.run("az account get-access-token --resource https://analysis.windows.net/powerbi/api --query accessToken -o tsv",
                       shell=True, capture_output=True, text=True).stdout.strip()
H = {"Authorization": f"Bearer {token}"}
models = {d["name"]: d["id"] for d in requests.get(f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets", headers=H).json()["value"]}
ref = lambda e, p: f"'{e}'[{p}]"

failures, checked = [], 0
for report in sorted((ROOT / "items").rglob("*.Report")):
    model = json.loads((report / "definition.pbir").read_text(encoding="utf-8"))["datasetReference"]["byPath"]["path"].split("/")[-1].removesuffix(".SemanticModel")
    for path in sorted(report.rglob("visual.json")):
        v = json.loads(path.read_text(encoding="utf-8"))["visual"]
        projections = [p["field"] for role in v.get("query", {}).get("queryState", {}).values() for p in role["projections"]]
        if not projections:
            continue
        columns = [ref(f["Column"]["Expression"]["SourceRef"]["Entity"], f["Column"]["Property"]) for f in projections if "Column" in f]
        measures = [f["Measure"]["Property"] for f in projections if "Measure" in f]
        args = columns + [f'"m{i}", [{m}]' for i, m in enumerate(measures)]
        query = f"EVALUATE TOPN ( 3, SUMMARIZECOLUMNS ( {', '.join(args)} ) )" if columns else f"EVALUATE ROW ( {', '.join(args)} )"
        r = requests.post(f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets/{models[model]}/executeQueries", headers=H,
                          json={"queries": [{"query": query}]}).json()
        ok = "results" in r and "error" not in r["results"][0] and len(r["results"][0]["tables"][0]["rows"]) > 0
        checked += 1
        name = f"{report.stem} / {path.parent.parent.parent.name} / {path.parent.name}"
        print("PASS" if ok else "FAIL", name, "" if ok else json.dumps(r)[:400])
        failures += [] if ok else [name]
print(f"{checked - len(failures)}/{checked} visuals return data")
assert not failures, failures
