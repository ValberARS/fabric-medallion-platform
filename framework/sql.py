"""Query a lakehouse SQL analytics endpoint (metadata is refreshed first so new Delta tables are visible).

python framework/sql.py framework "SELECT * FROM metadata.load_run_log"
"""
import os, struct, subprocess, sys, time, requests, pyodbc
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
token = lambda resource: subprocess.run(f"az account get-access-token --resource {resource} --query accessToken -o tsv",
                                        shell=True, capture_output=True, text=True).stdout.strip()
API, WS = os.environ["FABRIC_API_BASE"], os.environ["FABRIC_WS_ID"]


def connect(layer, refresh=True):
    """pyodbc connection to lh_<layer>'s SQL analytics endpoint (Entra token of the az CLI user)."""
    headers = {"Authorization": f"Bearer {token('https://api.fabric.microsoft.com')}"}
    endpoint = requests.get(f"{API}/workspaces/{WS}/lakehouses/{os.environ[f'FABRIC_LH_{layer.upper()}_ID']}",
                            headers=headers).json()["properties"]["sqlEndpointProperties"]
    if refresh:
        r = requests.post(f"{API}/workspaces/{WS}/sqlEndpoints/{endpoint['id']}/refreshMetadata", headers=headers, json={})
        while r.status_code == 202 and requests.get(r.headers["Location"], headers=headers).json()["status"] in ("NotStarted", "Running"):
            time.sleep(3)
    t = token("https://database.windows.net").encode("utf-16-le")
    database = os.environ.get(f"FABRIC_LH_{layer.upper()}_NAME", f"lh_{layer}")  # e.g. the Dataverse link lakehouse has a generated name
    return pyodbc.connect(f"Driver={{ODBC Driver 18 for SQL Server}};Server={endpoint['connectionString']};Database={database};Encrypt=yes",
                          attrs_before={1256: struct.pack("<I", len(t)) + t}, autocommit=True)


if __name__ == "__main__":
    layer, query = sys.argv[1], sys.argv[2]
    cur = connect(layer).execute(query)
    print(" | ".join(c[0] for c in cur.description))
    for row in cur.fetchall():
        print(" | ".join("" if v is None else str(v) for v in row))
