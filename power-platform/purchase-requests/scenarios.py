"""Demo scenarios for the Purchase Requests flow: create submitted requests through the Dataverse API (as the app does) and print
what the budget check wrote back. Each scenario exercises one branch of the approval rules.

python power-platform/purchase-requests/scenarios.py create <name>   # submit one scenario
python power-platform/purchase-requests/scenarios.py status          # show the requests and their check
"""
import sys

import requests

from dataverse import API, H

SCENARIOS = {  # name: (cost center, title, amount, vendor, justification) -> expected route
    "owner": ("CC-110", "Aluminium tubing for frame prototypes", 3200, "Bergeron Off-Roads",
              "Material for the 2027 frame prototype run."),                      # within budget, <= 5k: owner only
    "director": ("CC-120", "Pedal assemblies restock", 18500, "Wood Fitness",
                 "Restock before the January production peak."),                  # within budget, 5k-50k: owner + director
    "over-budget": ("CC-130", "Tire and tube safety stock", 120000, "Electronic Bike Repair & Supplies",
                    "Safety stock for Q1; the accessories budget is nearly used up."),  # over budget: owner + director + CFO
}


def create(name):
    code, title, amount, vendor, justification = SCENARIOS[name]
    cc = requests.get(f"{API}/sbi_costcenters?$filter=sbi_code eq '{code}'&$select=sbi_costcenterid", headers=H).json()["value"][0]["sbi_costcenterid"]
    r = requests.post(f"{API}/sbi_purchaserequests", headers={**H, "Prefer": "return=representation"}, json={
        "sbi_name": title, "sbi_amount": amount, "sbi_vendor": vendor, "sbi_justification": justification, "sbi_neededby": "2026-12-15",
        "sbi_status": 612340002, "sbi_CostCenter@odata.bind": f"/sbi_costcenters({cc})"})
    assert r.status_code < 300, r.text[:500]
    print(name, r.json()["sbi_requestnumber"], "submitted")


def status():
    rows = requests.get(f"{API}/sbi_purchaserequests?$select=sbi_requestnumber,sbi_name,sbi_amount,sbi_status,sbi_budgetcheck,sbi_approvallevel,"
                        "sbi_budgetamount,sbi_actualamount,sbi_committedamount,sbi_availableamount,sbi_decisioncomment&$orderby=createdon",
                        headers={**H, "Prefer": 'odata.include-annotations="OData.Community.Display.V1.FormattedValue"'}).json()["value"]
    fv = lambda r, k: r.get(f"{k}@OData.Community.Display.V1.FormattedValue", r.get(k))
    for r in rows:
        print(f"{r['sbi_requestnumber']} {r['sbi_name'][:40]:<40} {fv(r, 'sbi_amount'):>12} | {fv(r, 'sbi_status')} | {fv(r, 'sbi_budgetcheck')} | "
              f"{fv(r, 'sbi_approvallevel')} | budget {fv(r, 'sbi_budgetamount')} actual {fv(r, 'sbi_actualamount')} committed {fv(r, 'sbi_committedamount')} "
              f"available {fv(r, 'sbi_availableamount')} | {r.get('sbi_decisioncomment') or ''}")


if __name__ == "__main__":
    create(sys.argv[2]) if sys.argv[1] == "create" else status()
