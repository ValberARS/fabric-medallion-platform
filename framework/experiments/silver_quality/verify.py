"""Silver quality evidence: row counts vs Bronze, referential integrity (orphan foreign keys), types and dp_ columns."""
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


def connect(layer):
    endpoint = requests.get(f"{API}/workspaces/{WS}/lakehouses/{os.environ[f'FABRIC_LH_{layer.upper()}_ID']}",
                            headers=H).json()["properties"]["sqlEndpointProperties"]
    r = requests.post(f"{API}/workspaces/{WS}/sqlEndpoints/{endpoint['id']}/refreshMetadata", headers=H, json={})
    while r.status_code == 202 and requests.get(r.headers["Location"], headers=H).json()["status"] in ("NotStarted", "Running"):
        time.sleep(3)
    return pyodbc.connect(f"Driver={{ODBC Driver 18 for SQL Server}};Server={endpoint['connectionString']};Database=lh_{layer};Encrypt=yes",
                          attrs_before={1256: struct.pack("<I", len(t)) + t})


framework, silver = connect("framework"), connect("silver")
control = {r.load_id: r for r in framework.execute(
    "SELECT load_id, source_object, last_status, last_row_count FROM metadata.load_control WHERE target_layer IN ('bronze', 'silver')").fetchall()}

counts = []
for load_id, r in control.items():
    if load_id.startswith("silver."):
        bronze = control[r.source_object.replace("lh_bronze.", "bronze.")]
        counts.append({"load_id": load_id, "status": r.last_status, "bronze_rows": bronze.last_row_count, "silver_rows": r.last_row_count,
                       "match": bronze.last_row_count == r.last_row_count})

# child table, foreign key, parent table, parent key: orphans = child rows whose non-null key has no parent
FOREIGN_KEYS = [
    ("commercial.sales_order_line", "sales_order_id", "commercial.sales_order", "sales_order_id"),
    ("commercial.sales_order_line", "product_id", "production.product", "product_id"),
    ("commercial.sales_order_line", "special_offer_id", "commercial.special_offer", "special_offer_id"),
    ("commercial.sales_order", "customer_id", "commercial.customer", "customer_id"),
    ("commercial.sales_order", "sales_person_id", "commercial.sales_person", "sales_person_id"),
    ("commercial.sales_order", "territory_id", "commercial.sales_territory", "territory_id"),
    ("commercial.customer", "person_id", "shared.person", "person_id"),
    ("commercial.customer", "store_id", "commercial.store", "store_id"),
    ("commercial.customer", "territory_id", "commercial.sales_territory", "territory_id"),
    ("commercial.sales_person", "sales_person_id", "shared.person", "person_id"),
    ("commercial.sales_territory", "country_region_code", "shared.country_region", "country_region_code"),
    ("production.product", "product_subcategory_id", "production.product_subcategory", "product_subcategory_id"),
    ("production.product_subcategory", "product_category_id", "production.product_category", "product_category_id"),
    ("shared.state_province", "country_region_code", "shared.country_region", "country_region_code"),
    ("shared.address", "state_province_id", "shared.state_province", "state_province_id"),
    ("commercial.sales_order", "ship_to_address_id", "shared.address", "address_id"),
    ("retail.sales_order_line", "customer_id", "retail.customer", "customer_id"),
    ("retail.sales_order_line", "product_id", "retail.product", "product_id"),
    ("retail.sales_order_line", "store_id", "retail.store", "store_id"),
]
integrity = []
for child, fk, parent, pk in FOREIGN_KEYS:
    orphans, filled = silver.execute(f"""
        SELECT SUM(CASE WHEN p.{pk} IS NULL THEN 1 ELSE 0 END), COUNT(*)
        FROM {child} c LEFT JOIN {parent} p ON p.{pk} = c.{fk} WHERE c.{fk} IS NOT NULL""").fetchone()
    integrity.append({"relationship": f"{child}.{fk} -> {parent}.{pk}", "rows_with_key": filled, "orphans": orphans or 0})

columns = silver.execute("""SELECT TABLE_SCHEMA + '.' + TABLE_NAME, COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS
                            WHERE TABLE_SCHEMA IN ('commercial', 'production', 'shared', 'retail')""").fetchall()
tables = sorted({c[0] for c in columns})
DP = {"dp_row_hash", "dp_source_system", "dp_batch_id", "dp_inserted_ts", "dp_updated_ts", "is_deleted"}
SUFFIX_TYPES = {"_date": {"date"}, "_amount": {"decimal"}, "_pct": {"decimal"}, "_rate": {"decimal"}, "_ts": {"datetime2"}}
types = [{"column": f"{table}.{name}", "type": dtype, "expected": sorted(expected)} for table, name, dtype in columns
         for suffix, expected in SUFFIX_TYPES.items() if name.endswith(suffix) and dtype not in expected]
missing_dp = [{"table": tb, "missing": sorted(DP - {c[1] for c in columns if c[0] == tb})} for tb in tables if DP - {c[1] for c in columns if c[0] == tb}]

result = {"row_counts": counts, "referential_integrity": integrity, "type_violations": types, "missing_dp_columns": missing_dp}
json.dump(result, open(ROOT / "result.json", "w"), indent=2, default=str)
lines = ["# Silver quality", "",
         f"- Row counts equal to Bronze: {sum(c['match'] for c in counts)}/{len(counts)} entities",
         f"- Relationships without orphans: {sum(i['orphans'] == 0 for i in integrity)}/{len(integrity)}",
         f"- Columns whose suffix and type disagree (`_date` date, `_amount`/`_pct`/`_rate` decimal, `_ts` timestamp): {len(types)}",
         f"- Tables missing technical `dp_` columns: {len(missing_dp)} of {len(tables)}", "",
         "## Referential integrity", "", "| relationship | rows with key | orphans |", "| --- | --- | --- |"]
lines += [f"| {i['relationship']} | {i['rows_with_key']:,} | {i['orphans']:,} |" for i in integrity]
lines += ["", "## Row counts", "", "| entity | status | bronze rows | silver rows |", "| --- | --- | --- | --- |"]
lines += [f"| {c['load_id']} | {c['status']} | {c['bronze_rows']:,} | {c['silver_rows']:,} |" for c in sorted(counts, key=lambda c: c["load_id"])]
(ROOT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[2:6]))
print("\n".join(f"ORPHANS {i}" for i in integrity if i["orphans"]), "\n".join(f"TYPE {x}" for x in types), sep="\n")
