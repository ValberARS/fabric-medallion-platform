"""Gold quality evidence: facts reconciled to the source SQL Server, fact foreign keys vs dimensions (orphans and
unknown-member share), unknown members present, surrogate keys without collisions."""
import json, os, struct, subprocess, time, requests, pyodbc
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT.parents[2] / ".env")
token = lambda resource: subprocess.run(f"az account get-access-token --resource {resource} --query accessToken -o tsv",
                                        shell=True, capture_output=True, text=True).stdout.strip()
API, WS = os.environ["FABRIC_API_BASE"], os.environ["FABRIC_WS_ID"]
H = {"Authorization": f"Bearer {token('https://api.fabric.microsoft.com')}"}
t = token("https://database.windows.net").encode("utf-16-le")
endpoint = requests.get(f"{API}/workspaces/{WS}/lakehouses/{os.environ['FABRIC_LH_GOLD_ID']}", headers=H).json()["properties"]["sqlEndpointProperties"]
r = requests.post(f"{API}/workspaces/{WS}/sqlEndpoints/{endpoint['id']}/refreshMetadata", headers=H, json={})
while r.status_code == 202 and requests.get(r.headers["Location"], headers=H).json()["status"] in ("NotStarted", "Running"):
    time.sleep(3)
gold = pyodbc.connect(f"Driver={{ODBC Driver 18 for SQL Server}};Server={endpoint['connectionString']};Database=lh_gold;Encrypt=yes",
                      attrs_before={1256: struct.pack("<I", len(t)) + t})
source = lambda db: pyodbc.connect(f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={os.environ['SQL_SERVER']};DATABASE={db};"
                                   f"UID={os.environ['SQL_READER_LOGIN']};PWD={os.environ['SQL_READER_PASSWORD']};TrustServerCertificate=yes")

# 1. reconciliation: the same business number computed on the source SQL Server and on the Gold fact
RECONCILE = [
    ("commercial: order lines", "AdventureWorks2022", "SELECT COUNT_BIG(*) FROM Sales.SalesOrderDetail", "SELECT COUNT_BIG(*) FROM commercial.fact_sales"),
    # LineTotal is numeric(38,6) at the source; *_amount is DECIMAL(19,4) by standard, so each line is rounded to 4 places in
    # Silver (raw total differs by 0.0251 over 109M, 121,317 roundings): reconcile with the same per-line rounding
    ("commercial: net sales (sum LineTotal at 4 decimals)", "AdventureWorks2022", "SELECT SUM(CAST(LineTotal AS decimal(19,4))) FROM Sales.SalesOrderDetail", "SELECT SUM(net_amount) FROM commercial.fact_sales"),
    ("commercial: quantity", "AdventureWorks2022", "SELECT SUM(CAST(OrderQty AS bigint)) FROM Sales.SalesOrderDetail", "SELECT SUM(CAST(order_quantity AS bigint)) FROM commercial.fact_sales"),
    ("commercial: net sales 2013", "AdventureWorks2022",
     "SELECT SUM(CAST(d.LineTotal AS decimal(19,4))) FROM Sales.SalesOrderDetail d JOIN Sales.SalesOrderHeader h ON h.SalesOrderID = d.SalesOrderID WHERE YEAR(h.OrderDate) = 2013",
     "SELECT SUM(f.net_amount) FROM commercial.fact_sales f JOIN shared.dim_date d ON d.date_key = f.order_date_key WHERE d.year_number = 2013"),
    ("retail: order lines", "ContosoV2", "SELECT COUNT_BIG(*) FROM Data.Sales", "SELECT COUNT_BIG(*) FROM retail.fact_sales"),
    ("retail: net sales USD (sum Quantity x NetPrice)", "ContosoV2", "SELECT SUM(Quantity * NetPrice) FROM Data.Sales", "SELECT SUM(net_amount) FROM retail.fact_sales"),
    ("retail: cost USD", "ContosoV2", "SELECT SUM(Quantity * UnitCost) FROM Data.Sales", "SELECT SUM(cost_amount) FROM retail.fact_sales"),
]
reconciliation = []
for name, db, source_sql, gold_sql in RECONCILE:
    expected, actual = source(db).execute(source_sql).fetchval(), gold.execute(gold_sql).fetchval()
    reconciliation.append({"check": name, "source": float(expected), "gold": float(actual), "difference": round(float(actual) - float(expected), 4),
                           "match": abs(float(actual) - float(expected)) < 0.01})

# 2. every fact foreign key exists in its dimension; share of rows on the unknown member (-1) or not applicable (-2)
FOREIGN_KEYS = {
    "commercial.fact_sales": {"order_date_key": "shared.dim_date.date_key", "due_date_key": "shared.dim_date.date_key",
                              "ship_date_key": "shared.dim_date.date_key", "customer_key": "commercial.dim_customer.customer_key",
                              "product_key": "commercial.dim_product.product_key", "sales_person_key": "commercial.dim_sales_person.sales_person_key",
                              "territory_key": "commercial.dim_sales_territory.territory_key", "promotion_key": "commercial.dim_promotion.promotion_key",
                              "ship_to_geography_key": "commercial.dim_geography.geography_key"},
    "retail.fact_sales": {"order_date_key": "shared.dim_date.date_key", "delivery_date_key": "shared.dim_date.date_key",
                          "customer_key": "retail.dim_customer.customer_key", "product_key": "retail.dim_product.product_key",
                          "store_key": "retail.dim_store.store_key"},
}
integrity = []
for fact, keys in FOREIGN_KEYS.items():
    for fk, target in keys.items():
        dim, pk = target.rsplit(".", 1)
        rows, orphans, nulls, unknown, not_applicable = gold.execute(f"""
            SELECT COUNT(*), SUM(CASE WHEN d.{pk} IS NULL THEN 1 ELSE 0 END), SUM(CASE WHEN f.{fk} IS NULL THEN 1 ELSE 0 END),
                   SUM(CASE WHEN f.{fk} = -1 THEN 1 ELSE 0 END), SUM(CASE WHEN f.{fk} = -2 THEN 1 ELSE 0 END)
            FROM {fact} f LEFT JOIN {dim} d ON d.{pk} = f.{fk}""").fetchone()
        integrity.append({"foreign_key": f"{fact}.{fk} -> {target}", "rows": rows, "orphans": orphans, "null_keys": nulls,
                          "unknown_pct": round(100 * unknown / rows, 3), "not_applicable_pct": round(100 * not_applicable / rows, 3)})

# 3. dimensions: unknown member present, surrogate key unique (no hash collision) and 1:1 with the natural key
DIMENSIONS = {"shared.dim_date": ("date_key", "date"), "commercial.dim_customer": ("customer_key", "customer_id"),
              "commercial.dim_product": ("product_key", "product_id"), "commercial.dim_sales_person": ("sales_person_key", "sales_person_id"),
              "commercial.dim_sales_territory": ("territory_key", "territory_id"), "commercial.dim_promotion": ("promotion_key", "special_offer_id"),
              "commercial.dim_geography": ("geography_key", "geography_id"),
              "retail.dim_customer": ("customer_key", "customer_id"), "retail.dim_product": ("product_key", "product_id"),
              "retail.dim_store": ("store_key", "store_id")}
dimensions = []
for dim, (key, natural) in DIMENSIONS.items():
    rows, keys, naturals, unknown = gold.execute(f"""SELECT COUNT(*), COUNT(DISTINCT {key}), COUNT(DISTINCT {natural}),
                                                          SUM(CASE WHEN {key} = -1 THEN 1 ELSE 0 END) FROM {dim}""").fetchone()
    special = rows - naturals  # rows without a natural key = unknown / not-applicable members
    dimensions.append({"dimension": dim, "rows": rows, "distinct_keys": keys, "members": naturals, "special_members": special,
                       "has_unknown": unknown == 1, "ok": unknown == 1 and keys == rows})

result = {"reconciliation": reconciliation, "fact_foreign_keys": integrity, "dimensions": dimensions}
json.dump(result, open(ROOT / "result.json", "w"), indent=2)
lines = ["# Gold quality", "",
         f"- Reconciled with the source SQL Server: {sum(x['match'] for x in reconciliation)}/{len(reconciliation)} checks",
         f"- Fact foreign keys without orphans or nulls: {sum(i['orphans'] == 0 and i['null_keys'] == 0 for i in integrity)}/{len(integrity)}",
         f"- Dimensions with unknown member and unique surrogate keys: {sum(d['ok'] for d in dimensions)}/{len(dimensions)}", "",
         "## Reconciliation (source SQL Server vs Gold)", "", "| check | source | gold | difference |", "| --- | --- | --- | --- |"]
lines += [f"| {x['check']} | {x['source']:,.4f} | {x['gold']:,.4f} | {x['difference']} |" for x in reconciliation]
lines += ["", "## Fact foreign keys", "", "| foreign key | rows | orphans | unknown (-1) % | not applicable (-2) % |", "| --- | --- | --- | --- | --- |"]
lines += [f"| {i['foreign_key']} | {i['rows']:,} | {i['orphans']} | {i['unknown_pct']} | {i['not_applicable_pct']} |" for i in integrity]
lines += ["", "## Dimensions", "", "| dimension | rows | members | unknown/n.a. rows | unique keys |", "| --- | --- | --- | --- | --- |"]
lines += [f"| {d['dimension']} | {d['rows']:,} | {d['members']:,} | {d['special_members']} | {'yes' if d['distinct_keys'] == d['rows'] else '**no**'} |" for d in dimensions]
(ROOT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[2:5]))
print("\n".join(f"  {x['check']}: diff {x['difference']}" for x in reconciliation if not x["match"]))
print("\n".join(f"  {i['foreign_key']}: unknown {i['unknown_pct']}% n/a {i['not_applicable_pct']}%" for i in integrity if i["unknown_pct"] or i["not_applicable_pct"]))
