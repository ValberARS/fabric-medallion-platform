"""Seed cost centers and budgets (Dataverse), upserted by alternate key / name, so the demo is reproducible.

Budgets are set against the actual spend in Gold (procurement.fact_purchase_order_line) to show every case in the demo:
room to spare (Raw Materials, Components), nearly used up (Accessories, Apparel: an extra request goes over budget and needs the CFO),
and no history (General & Admin). Owners are the demo user (single-user tenant); in a real tenant each cost center has its own.

python power-platform/purchase-requests/seed.py
"""
import requests

from dataverse import API, H

COST_CENTERS = [  # code, name, spend category (actuals mapping), {fiscal year: budget USD}
    ("CC-110", "Raw Materials", "Raw materials", {2025: 7_500_000, 2026: 18_000_000}),
    ("CC-120", "Components", "Components", {2025: 8_500_000, 2026: 20_000_000}),
    ("CC-130", "Accessories", "Accessories", {2025: 4_200_000, 2026: 7_800_000}),
    ("CC-140", "Apparel", "Clothing", {2025: 200_000, 2026: 2_000_000}),
    ("CC-900", "General & Admin", None, {2025: 240_000, 2026: 250_000}),
]


def main():
    me = requests.get(f"{API}/WhoAmI", headers=H).json()["UserId"]
    owner = requests.get(f"{API}/systemusers({me})?$select=internalemailaddress", headers=H).json()["internalemailaddress"]
    for code, name, category, budgets in COST_CENTERS:
        r = requests.patch(f"{API}/sbi_costcenters(sbi_code='{code}')", headers={**H, "Prefer": "return=representation"},
                           json={"sbi_name": f"{code} {name}", "sbi_spendcategory": category, "sbi_owneremail": owner})
        assert r.status_code < 300, r.text[:400]
        cc = r.json()["sbi_costcenterid"]
        for year, amount in budgets.items():
            label = f"{code} FY{year}"
            found = requests.get(f"{API}/sbi_budgets?$filter=sbi_name eq '{label}'&$select=sbi_budgetid", headers=H).json()["value"]
            body = {"sbi_name": label, "sbi_fiscalyear": year, "sbi_amount": amount, "sbi_CostCenter@odata.bind": f"/sbi_costcenters({cc})"}
            if found:
                rr = requests.patch(f"{API}/sbi_budgets({found[0]['sbi_budgetid']})", headers=H, json=body)
            else:
                rr = requests.post(f"{API}/sbi_budgets", headers=H, json=body)
            assert rr.status_code < 300, rr.text[:400]
        print(code, name, budgets)


if __name__ == "__main__":
    main()
