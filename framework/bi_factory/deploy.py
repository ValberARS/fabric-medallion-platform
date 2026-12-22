"""BI factory, step 3: deploy items/ (written by build.py and report.py) to the workspace, in the same folders.
Each semantic model is created or updated, reframed (Direct Lake) and gated: every measure evaluates without error and
DAX = SQL on lh_gold for the checks in GATES. Reports are then deployed bound to their model.

python framework/bi_factory/deploy.py            # models + reports
python framework/bi_factory/deploy.py models     # models only
"""
import base64, json, os, re, struct, subprocess, sys, time, requests, pyodbc
from pathlib import Path
from dotenv import load_dotenv
from models import MODELS

ROOT = Path(__file__).parent
load_dotenv(ROOT.parents[1] / ".env")
ITEMS = ROOT / "items"
API, WS = os.environ["FABRIC_API_BASE"], os.environ["FABRIC_WS_ID"]
token = lambda resource: subprocess.run(f"az account get-access-token --resource {resource} --query accessToken -o tsv",
                                        shell=True, capture_output=True, text=True).stdout.strip()
H = {"Authorization": f"Bearer {token('https://api.fabric.microsoft.com')}"}
PBI = {"Authorization": f"Bearer {token('https://analysis.windows.net/powerbi/api')}"}

# DAX = SQL gates per model: (name, DAX table expression, SQL on lh_gold); both return comparable rows
GATES = {
    "Commercial Sales": [
        ("net sales, orders, customers",
         'ROW ( "a", [Net Sales], "b", [Orders], "c", [Customers] )',
         "SELECT SUM(net_amount), COUNT(DISTINCT sales_order_code), COUNT(DISTINCT customer_key) FROM commercial.fact_sales"),
        ("net sales and margin by year",
         "SUMMARIZECOLUMNS ( 'Date'[Year], \"a\", [Net Sales], \"b\", [Margin] )",
         "SELECT d.year_number, SUM(f.net_amount), SUM(f.margin_amount) FROM commercial.fact_sales f JOIN shared.dim_date d ON d.date_key = f.order_date_key GROUP BY d.year_number"),
        ("net sales by territory group",
         "SUMMARIZECOLUMNS ( Territory[Territory Group], \"a\", [Net Sales] )",
         "SELECT t.territory_group_name, SUM(f.net_amount) FROM commercial.fact_sales f JOIN commercial.dim_sales_territory t ON t.territory_key = f.territory_key GROUP BY t.territory_group_name"),
        ("net sales PY by category for 2013 = 2012 actuals",
         "CALCULATETABLE ( SUMMARIZECOLUMNS ( 'Product'[Category], \"a\", [Net Sales PY] ), 'Date'[Year] = 2013 )",
         "SELECT p.product_category_name, SUM(f.net_amount) FROM commercial.fact_sales f JOIN commercial.dim_product p ON p.product_key = f.product_key WHERE f.order_date_key BETWEEN 20120101 AND 20121231 GROUP BY p.product_category_name"),
        ("net sales PY for partial 2014 = Jan..Jun 2013 by country (like for like)",
         "CALCULATETABLE ( SUMMARIZECOLUMNS ( 'Geography'[Country], \"a\", [Net Sales PY] ), 'Date'[Year] = 2014 )",
         "SELECT g.country_region_name, SUM(f.net_amount) FROM commercial.fact_sales f JOIN commercial.dim_geography g ON g.geography_key = f.ship_to_geography_key WHERE f.order_date_key BETWEEN 20130101 AND 20130630 GROUP BY g.country_region_name"),
        ("net sales and customers by ship-to country",
         "SUMMARIZECOLUMNS ( Geography[Country], \"a\", [Net Sales], \"b\", [Customers] )",
         "SELECT g.country_region_name, SUM(f.net_amount), COUNT(DISTINCT f.customer_key) FROM commercial.fact_sales f JOIN commercial.dim_geography g ON g.geography_key = f.ship_to_geography_key GROUP BY g.country_region_name"),
    ],
    "Retail Sales": [
        ("net sales, orders, customers",
         'ROW ( "a", [Net Sales], "b", [Orders], "c", [Customers] )',
         "SELECT SUM(net_amount), COUNT(DISTINCT sales_order_id), COUNT(DISTINCT customer_key) FROM retail.fact_sales"),
        ("net sales and margin by year",
         "SUMMARIZECOLUMNS ( 'Date'[Year], \"a\", [Net Sales], \"b\", [Margin] )",
         "SELECT d.year_number, SUM(f.net_amount), SUM(f.margin_amount) FROM retail.fact_sales f JOIN shared.dim_date d ON d.date_key = f.order_date_key GROUP BY d.year_number"),
        ("net sales PY for partial 2024 = Jan 1..Apr 20 2023 by category (like for like)",
         "CALCULATETABLE ( SUMMARIZECOLUMNS ( 'Product'[Category], \"a\", [Net Sales PY] ), 'Date'[Year] = 2024 )",
         "SELECT p.product_category_name, SUM(f.net_amount) FROM retail.fact_sales f JOIN retail.dim_product p ON p.product_key = f.product_key WHERE f.order_date_key BETWEEN 20230101 AND 20230420 GROUP BY p.product_category_name"),
        ("net sales local currency by currency",
         "SUMMARIZECOLUMNS ( Sales[Currency], \"a\", [Net Sales Local Currency] )",
         "SELECT currency_code, SUM(net_local_amount) FROM retail.fact_sales GROUP BY currency_code"),
    ],
    "Procurement Budget": [
        ("budget and actual spend by cost center and fiscal year",
         "SUMMARIZECOLUMNS ( 'Cost Center'[Cost Center Code], 'Fiscal Year'[Fiscal Year], \"a\", [Budget], \"b\", [Actual Spend] )",
         "SELECT cc.cost_center_code, y.fiscal_year, b.budget, a.actual FROM procurement.dim_cost_center cc CROSS JOIN procurement.dim_fiscal_year y "
         "LEFT JOIN (SELECT cost_center_key, fiscal_year, SUM(budget_amount) budget FROM procurement.fact_budget GROUP BY cost_center_key, fiscal_year) b "
         "ON b.cost_center_key = cc.cost_center_key AND b.fiscal_year = y.fiscal_year "
         "LEFT JOIN (SELECT cost_center_key, fiscal_year, SUM(line_amount) actual FROM procurement.fact_purchase_order_line GROUP BY cost_center_key, fiscal_year) a "
         "ON a.cost_center_key = cc.cost_center_key AND a.fiscal_year = y.fiscal_year WHERE b.budget IS NOT NULL OR a.actual IS NOT NULL"),
        ("actual spend and purchase orders by vendor credit rating",
         "SUMMARIZECOLUMNS ( Vendor[Credit Rating], \"a\", [Actual Spend], \"b\", [Orders Placed] )",
         "SELECT v.credit_rating_name, SUM(f.line_amount), COUNT(DISTINCT f.purchase_order_id) FROM procurement.fact_purchase_order_line f "
         "JOIN procurement.dim_vendor v ON v.vendor_key = f.vendor_key GROUP BY v.credit_rating_name"),
    ],
}


def api(path, method="GET", body=None):
    r = requests.request(method, f"{API}/{path}", headers=H, json=body)
    if r.status_code == 202 and "Location" in r.headers:
        operation = r.headers["Location"]
        while (state := requests.get(operation, headers=H).json())["status"] in ("NotStarted", "Running"):
            time.sleep(3)
        assert state["status"] == "Succeeded", json.dumps(state)[:800]
        result = requests.get(f"{operation}/result", headers=H)
        return result.json() if result.status_code == 200 and result.text else {}
    assert r.status_code < 400, f"{method} {path}: {r.status_code} {r.text[:800]}"
    return r.json() if r.text else {}


def dax(model_id, query):
    r = requests.post(f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets/{model_id}/executeQueries", headers=PBI,
                      json={"queries": [{"query": query}], "serializerSettings": {"includeNulls": True}}).json()
    assert "results" in r and "error" not in r["results"][0], json.dumps(r)[:1500]
    return [list(row.values()) for row in r["results"][0]["tables"][0]["rows"]]


def normalize(rows):  # order-insensitive, numbers rounded to cents
    return sorted(tuple(round(float(v), 2) if isinstance(v, (int, float)) or hasattr(v, "as_tuple") else v for v in row) for row in rows)


endpoint = api(f"workspaces/{WS}/lakehouses/{os.environ['FABRIC_LH_GOLD_ID']}")["properties"]["sqlEndpointProperties"]
t = token("https://database.windows.net").encode("utf-16-le")
gold = pyodbc.connect(f"Driver={{ODBC Driver 18 for SQL Server}};Server={endpoint['connectionString']};Database=lh_gold;Encrypt=yes",
                      attrs_before={1256: struct.pack("<I", len(t)) + t})

folders = api(f"workspaces/{WS}/folders")["value"]
existing = {(i["type"], i["displayName"]): i["id"] for i in api(f"workspaces/{WS}/items")["value"]}
kinds = [".SemanticModel"] + ([] if sys.argv[1:] == ["models"] else [".Report"])
models, failures = {}, []
for item in [p for k in kinds for p in sorted(ITEMS.rglob(f"*{k}"))]:
    parent = None
    for part in item.parent.relative_to(ITEMS).parts:
        folder = next((f for f in folders if f["displayName"] == part and f.get("parentFolderId") == parent), None)
        if not folder:
            folder = api(f"workspaces/{WS}/folders", "POST", {"displayName": part} | ({"parentFolderId": parent} if parent else {}))
            folders.append(folder)
        parent = folder["id"]
    kind, name = ("SemanticModel" if item.suffix == ".SemanticModel" else "Report"), item.stem
    files = {p.relative_to(item).as_posix(): p.read_bytes() for p in item.rglob("*") if p.is_file() and not any(s.startswith(".") for s in p.relative_to(item).parts)}
    if kind == "Report":  # bind to the deployed model (the PBIP keeps a byPath reference for Desktop)
        model = json.loads(files["definition.pbir"])["datasetReference"]["byPath"]["path"].split("/")[-1].removesuffix(".SemanticModel")
        files["definition.pbir"] = json.dumps({"version": "4.0", "datasetReference": {"byConnection": {
            "connectionString": None, "pbiServiceModelId": None, "pbiModelVirtualServerName": "sobe_wowvirtualserver",
            "pbiModelDatabaseName": models.get(model) or existing[("SemanticModel", model)], "name": "EntityDataSource",
            "connectionType": "pbiServiceXmlaStyleLive"}}}).encode()
    parts = [{"path": path, "payloadType": "InlineBase64", "payload": base64.b64encode(content).decode()} for path, content in files.items()]
    if (kind, name) in existing:
        api(f"workspaces/{WS}/items/{existing[(kind, name)]}/updateDefinition", "POST", {"definition": {"parts": parts}})
    else:
        api(f"workspaces/{WS}/items", "POST", {"displayName": name, "type": kind, "folderId": parent, "definition": {"parts": parts}})
        existing = {(i["type"], i["displayName"]): i["id"] for i in api(f"workspaces/{WS}/items")["value"]}
    item_id = existing[(kind, name)]
    print(kind, name, item_id, flush=True)
    if kind != "SemanticModel":
        continue
    models[name] = item_id
    refresh = requests.post(f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets/{item_id}/refreshes", headers=PBI, json={"type": "full"})
    assert refresh.status_code == 202, refresh.text[:800]
    while (state := requests.get(f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets/{item_id}/refreshes?$top=1",
                                 headers=PBI).json()["value"][0])["status"] == "Unknown":
        time.sleep(5)
    assert state["status"] == "Completed", json.dumps(state)[:1500]
    print("  framed", state["status"], flush=True)
    tmdl = (item / f"definition/tables/{MODELS[name].get('measures_table', 'Sales')}.tmdl").read_text(encoding="utf-8")
    measures = [m.strip("'").replace("''", "'") for m in re.findall(r"^\tmeasure (.+?) = ", tmdl, re.M)]
    values = dax(item_id, "EVALUATE ROW ( " + ", ".join(f'"{m}", [{m}]' for m in measures) + " )")[0]
    print(f"  {len(measures)} measures evaluate without error", flush=True)
    for check, dax_table, sql in GATES[name]:
        ok = normalize(dax(item_id, f"EVALUATE {dax_table}")) == normalize(gold.execute(sql).fetchall())
        print(f"  gate {'PASS' if ok else 'FAIL'}: {check}", flush=True)
        failures += [] if ok else [f"{name}: {check}"]
    (ROOT / "results" ).mkdir(exist_ok=True)
    (ROOT / "results" / f"{name}.json").write_text(json.dumps(dict(zip(measures, values)), indent=2, default=str), encoding="utf-8")
assert not failures, f"DAX differs from SQL: {failures}"
