"""Compare exact source row counts with the Bronze counts recorded in metadata.load_control (last run)."""
import json, os, struct, subprocess, time, requests, pyodbc
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT.parents[2] / ".env")
token = lambda resource: subprocess.run(f"az account get-access-token --resource {resource} --query accessToken -o tsv",
                                        shell=True, capture_output=True, text=True).stdout.strip()
API, WS = os.environ["FABRIC_API_BASE"], os.environ["FABRIC_WS_ID"]
H = {"Authorization": f"Bearer {token('https://api.fabric.microsoft.com')}"}
endpoint = requests.get(f"{API}/workspaces/{WS}/lakehouses/{os.environ['FABRIC_LH_FRAMEWORK_ID']}",
                        headers=H).json()["properties"]["sqlEndpointProperties"]
r = requests.post(f"{API}/workspaces/{WS}/sqlEndpoints/{endpoint['id']}/refreshMetadata", headers=H, json={})
while r.status_code == 202 and requests.get(r.headers["Location"], headers=H).json()["status"] in ("NotStarted", "Running"):
    time.sleep(3)
t = token("https://database.windows.net").encode("utf-16-le")
fabric = pyodbc.connect(f"Driver={{ODBC Driver 18 for SQL Server}};Server={endpoint['connectionString']};Database=lh_framework;Encrypt=yes",
                        attrs_before={1256: struct.pack("<I", len(t)) + t})
loads = fabric.execute("""SELECT load_id, source_database, source_object, last_status, last_row_count,
                                 DATEDIFF(second, last_started_at, last_ended_at) AS secs
                          FROM metadata.load_control WHERE is_active = 1 AND target_layer = 'bronze'""").fetchall()

source = {db: pyodbc.connect(f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={os.environ['SQL_SERVER']};DATABASE={db};"
                             f"UID={os.environ['SQL_READER_LOGIN']};PWD={os.environ['SQL_READER_PASSWORD']};TrustServerCertificate=yes")
          for db in {l.source_database for l in loads}}
bronze_endpoint = requests.get(f"{API}/workspaces/{WS}/lakehouses/{os.environ['FABRIC_LH_BRONZE_ID']}",
                               headers=H).json()["properties"]["sqlEndpointProperties"]
r = requests.post(f"{API}/workspaces/{WS}/sqlEndpoints/{bronze_endpoint['id']}/refreshMetadata", headers=H, json={})
while r.status_code == 202 and requests.get(r.headers["Location"], headers=H).json()["status"] in ("NotStarted", "Running"):
    time.sleep(3)
bronze = pyodbc.connect(f"Driver={{ODBC Driver 18 for SQL Server}};Server={bronze_endpoint['connectionString']};Database=lh_bronze;Encrypt=yes",
                        attrs_before={1256: struct.pack("<I", len(t)) + t})
bronze_columns = {f"bronze.{s}.{n}": c for s, n, c in bronze.execute(
    "SELECT TABLE_SCHEMA, TABLE_NAME, COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS GROUP BY TABLE_SCHEMA, TABLE_NAME").fetchall()}

results = []
for l in loads:
    schema, table = l.source_object.split(".")[1:]
    cn = source[l.source_database]
    expected = cn.execute(f"SELECT COUNT_BIG(*) FROM [{schema}].[{table}]").fetchval()
    expected_columns = cn.execute("SELECT COUNT(*) FROM sys.columns WHERE object_id = OBJECT_ID(?)", f"[{schema}].[{table}]").fetchval()
    results.append({"load_id": l.load_id, "status": l.last_status, "source_rows": expected, "bronze_rows": l.last_row_count,
                    "source_columns": expected_columns, "bronze_columns": bronze_columns.get(l.load_id),
                    "match": expected == l.last_row_count and expected_columns == bronze_columns.get(l.load_id), "seconds": l.secs})

results.sort(key=lambda x: (x["match"], -x["source_rows"]))
json.dump(results, open(ROOT / "result.json", "w"), indent=2)
ok = sum(r["match"] for r in results)
lines = ["# Bronze full load", "", f"{ok}/{len(results)} tables match the source exactly (row count and column count); "
         f"{sum(r['bronze_rows'] or 0 for r in results):,} rows, {sum(r['bronze_columns'] or 0 for r in results)} columns landed.", "",
         "| load_id | status | source rows | bronze rows | source cols | bronze cols | match | seconds |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
lines += [f"| {r['load_id']} | {r['status']} | {r['source_rows']:,} | {r['bronze_rows'] if r['bronze_rows'] is None else format(r['bronze_rows'], ',')} "
          f"| {r['source_columns']} | {r['bronze_columns']} | {'yes' if r['match'] else '**no**'} | {r['seconds']} |" for r in results]
(ROOT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[:3]))
print("\n".join(f"MISMATCH {r}" for r in results if not r["match"]))
