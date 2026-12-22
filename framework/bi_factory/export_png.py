"""Export every page of the deployed reports to PNG (Power BI ExportTo API) into framework/bi_factory/screenshots/,
the visual QA evidence and the portfolio images."""
import io, os, subprocess, time, zipfile, requests
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT.parents[1] / ".env")
WS = os.environ["FABRIC_WS_ID"]
token = subprocess.run("az account get-access-token --resource https://analysis.windows.net/powerbi/api --query accessToken -o tsv",
                       shell=True, capture_output=True, text=True).stdout.strip()
H = {"Authorization": f"Bearer {token}"}
BASE = f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/reports"
out = ROOT / "screenshots"
out.mkdir(exist_ok=True)

for report in requests.get(BASE, headers=H).json()["value"]:
    if not report["name"].endswith("Executive Overview"):
        continue
    job = requests.post(f"{BASE}/{report['id']}/ExportTo", headers=H, json={"format": "PNG"})
    job.raise_for_status()
    while (state := requests.get(f"{BASE}/{report['id']}/exports/{job.json()['id']}", headers=H).json())["status"] in ("NotStarted", "Running"):
        time.sleep(5)
    assert state["status"] == "Succeeded", state
    content = requests.get(state["resourceLocation"], headers=H).content
    slug = report["name"].split(" - ")[0].lower().replace(" ", "-")
    if content[:2] == b"PK":  # several pages: a zip with one PNG per page
        for i, name in enumerate(sorted(zipfile.ZipFile(io.BytesIO(content)).namelist())):
            (out / f"{slug}-{i + 1}.png").write_bytes(zipfile.ZipFile(io.BytesIO(content)).read(name))
    else:
        (out / f"{slug}-1.png").write_bytes(content)
    print("exported", report["name"])
