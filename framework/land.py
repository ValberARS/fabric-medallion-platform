"""Catalog the source databases and seed metadata.load_control (Bronze from the catalog, Silver/Gold from sql/).

Reads the local SQL Server as fabric_reader (read-only), writes framework/metadata/source_catalog.csv and
framework/metadata/load_control.csv (versioned seed), and uploads both to lh_framework Files/metadata/.
"""
import csv, os, re, subprocess, pyodbc, requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
SOURCES = {"adventureworks": "AdventureWorks2022", "contoso": "ContosoV2"}
CONNECTIONS = {"adventureworks": os.environ["FABRIC_CONN_ADVENTUREWORKS_ID"], "contoso": os.environ["FABRIC_CONN_CONTOSO_ID"]}
INACTIVE = {("adventureworks", "dbo"): "technical log tables, not business data",
            ("adventureworks", "Person.Password"): "password hashes: never land credentials in the lake"}
CAST = {"hierarchyid": "CAST([{c}].ToString() AS nvarchar(4000))", "geography": "CAST([{c}].ToString() AS nvarchar(4000))",
        "xml": "CAST([{c}] AS nvarchar(max))", "uniqueidentifier": "CAST([{c}] AS char(36))",
        "time": "CAST([{c}] AS varchar(16))"}  # Delta has no time type (Copy fails with interim type TimeSpan)
out = os.path.join(os.path.dirname(__file__), "metadata")
os.makedirs(out, exist_ok=True)


def snake(name):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower()


catalog, control = [], []
for system, db in SOURCES.items():
    cn = pyodbc.connect(f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={os.environ['SQL_SERVER']};DATABASE={db};"
                        f"UID={os.environ['SQL_READER_LOGIN']};PWD={os.environ['SQL_READER_PASSWORD']};TrustServerCertificate=yes")
    rows = cn.execute("""
        -- base system type: alias types (Name, Flag, Phone...) are invisible in sys.types to a read-only login,
        -- so a join on sys.types silently drops their columns; 240 = CLR types (hierarchyid, geography) keep their own name
        SELECT s.name, t.name, c.name, c.column_id,
               CASE WHEN c.system_type_id = 240 THEN TYPE_NAME(c.user_type_id) ELSE TYPE_NAME(c.system_type_id) END,
               c.max_length, c.is_nullable,
               CASE WHEN ic.column_id IS NULL THEN 0 ELSE 1 END,
               (SELECT SUM(p.rows) FROM sys.partitions p WHERE p.object_id = t.object_id AND p.index_id IN (0, 1))
        FROM sys.tables t
        JOIN sys.schemas s ON s.schema_id = t.schema_id
        JOIN sys.columns c ON c.object_id = t.object_id
        LEFT JOIN sys.indexes i ON i.object_id = t.object_id AND i.is_primary_key = 1
        LEFT JOIN sys.index_columns ic ON ic.object_id = t.object_id AND ic.index_id = i.index_id AND ic.column_id = c.column_id
        ORDER BY s.name, t.name, c.column_id""").fetchall()
    tables = {}
    for schema, table, col, ordinal, dtype, max_len, nullable, is_pk, row_count in rows:
        catalog.append({"source_system": system, "source_database": db, "source_schema": schema, "source_table": table,
                        "column_name": col, "ordinal": ordinal, "data_type": dtype, "max_length": max_len,
                        "is_nullable": int(nullable), "is_pk": is_pk, "row_count": row_count})
        t = tables.setdefault((schema, table), {"rows": row_count, "cols": [], "keys": []})
        t["cols"].append(CAST.get(dtype, "[{c}]").format(c=col) + (f" AS [{col}]" if dtype in CAST else ""))
        t["keys"] += [col] if is_pk else []
    for (schema, table), t in tables.items():
        reason = INACTIVE.get((system, schema)) or INACTIVE.get((system, f"{schema}.{table}"))
        control.append({"target_layer": "bronze", "target_schema": system, "target_table": snake(table),
                        "domain": snake(schema) if system == "adventureworks" else system,
                        "source_system": system, "source_object": f"{db}.{schema}.{table}", "load_method": "copy",
                        "connection_id": CONNECTIONS[system], "source_database": db,
                        "source_query": f"SELECT {', '.join(t['cols'])} FROM [{schema}].[{table}]", "key_columns": ",".join(t["keys"]),
                        "load_sequence": 1, "load_weight": t["rows"], "is_active": int(reason is None),
                        "notes": reason or ""})

# Silver / Gold: one versioned SQL file per target, sql/<layer>/<domain>/<table-in-kebab>.sql, header "-- key: col1, col2";
# weight = rows of the tables it reads; sequence = Silver 2, Gold dimensions 3, Gold facts 4 (facts look up dimension keys)
weights = {f"lh_bronze.{c['target_schema']}.{c['target_table']}": c["load_weight"] for c in control}
source_systems = {f"lh_bronze.{c['target_schema']}.{c['target_table']}": c["source_system"] for c in control}
root = Path(__file__).parent.parent
for layer in ("silver", "gold"):
    for path in sorted(root.glob(f"sql/{layer}/*/*.sql")):
        domain, table, query = path.parent.name, path.stem.replace("-", "_"), path.read_text(encoding="utf-8")
        reads = sorted(set(re.findall(r"\b(lh_(?:bronze|silver|gold)\.\w+\.\w+)\b", query)))
        row = {"target_layer": layer, "target_schema": domain, "target_table": table, "domain": domain,
               "source_system": ",".join(sorted({s for r in reads for s in source_systems.get(r, "").split(",") if s})),
               "source_object": ",".join(reads), "load_method": "spark_sql", "connection_id": "", "source_database": "",
               "source_query": query, "key_columns": re.search(r"^-- key: (.+)$", query, re.M)[1].replace(" ", ""),
               "load_sequence": 2 if layer == "silver" else 4 if table.startswith(("fact_", "bridge_", "agg_")) else 3,
               "load_weight": sum(weights.get(r, 0) for r in reads), "is_active": 1, "notes": path.relative_to(root).as_posix()}
        control.append(row)
        weights[f"lh_{layer}.{domain}.{table}"] = row["load_weight"]
        source_systems[f"lh_{layer}.{domain}.{table}"] = row["source_system"]

for name, data in {"source_catalog.csv": catalog, "load_control.csv": control}.items():
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    print(name, len(data), "rows")

token = subprocess.run("az account get-access-token --resource https://storage.azure.com --query accessToken -o tsv",
                       shell=True, capture_output=True, text=True).stdout.strip()
base = f"https://onelake.dfs.fabric.microsoft.com/{os.environ['FABRIC_WS_ID']}/{os.environ['FABRIC_LH_FRAMEWORK_ID']}/Files/metadata"
for name in ["source_catalog.csv", "load_control.csv"]:
    body = open(os.path.join(out, name), "rb").read()
    h = {"Authorization": f"Bearer {token}"}
    requests.put(f"{base}/{name}?resource=file", headers=h).raise_for_status()
    requests.patch(f"{base}/{name}?action=append&position=0", headers=h, data=body).raise_for_status()
    requests.patch(f"{base}/{name}?action=flush&position={len(body)}", headers=h).raise_for_status()
    print("uploaded", f"lh_framework/Files/metadata/{name}")
for layer in ("bronze", "silver", "gold"):
    rows = [r for r in control if r["target_layer"] == layer]
    print(layer, "active", sum(r["is_active"] for r in rows), "of", len(rows))
