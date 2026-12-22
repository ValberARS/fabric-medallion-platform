"""DAX tools of the Sales Insights agent: render the templates exactly as the agent flows do, run them on the deployed
Commercial Sales model (Power BI executeQueries, same API as the connector action) and compare with SQL on Gold.

python power-platform/sales-insights-agent/tools.py   → evidence in power-platform/sales-insights-agent/validation/result.json
"""
import json
import sys
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "framework"))
from sql import WS, connect, token  # noqa: E402

MODEL = "00000000-0000-0000-0000-000000000004"  # Commercial Sales
# the only column references a flow may put in {{DIMENSION}}: same table in the flow (Compose "Dimension map")
DIMENSIONS = {
    "Country": "Geography[Country]", "Territory Group": "Territory[Territory Group]", "Category": "Product[Category]",
    "Subcategory": "Product[Subcategory]", "Product": "Product[Product]", "Sales Person": "'Sales Person'[Sales Person]",
    "Customer": "Customer[Customer]", "Month": "'Date'[Year Month]",
}


def text(value):
    """DAX string literal content: the flow does replace(value, '"', '""') and trims to 100 characters."""
    return (value or "").strip()[:100].replace('"', '""')


def render(template, year=0, country="", category="", territory_group="", dimension=None, top=10):
    dax = (HERE / "dax" / template).read_text(encoding="utf-8")
    values = {"YEAR": str(int(year or 0)), "COUNTRY": text(country), "CATEGORY": text(category),
              "TERRITORY_GROUP": text(territory_group), "TOP": str(max(1, min(50, int(top or 10))))}
    if dimension is not None:
        values["DIMENSION"] = DIMENSIONS[dimension]
    for key, value in values.items():
        dax = dax.replace("{{" + key + "}}", value)
    return dax


PBI = {"Authorization": f"Bearer {token('https://analysis.windows.net/powerbi/api')}"}


def run(dax):
    r = requests.post(f"https://api.powerbi.com/v1.0/myorg/groups/{WS}/datasets/{MODEL}/executeQueries", headers=PBI,
                      json={"queries": [{"query": dax}], "serializerSettings": {"includeNulls": True}}).json()
    assert "results" in r and "error" not in r["results"][0], json.dumps(r)[:1200]
    return [{k.split("[")[-1].rstrip("]"): v for k, v in row.items()} for row in r["results"][0]["tables"][0]["rows"]]


SQL_BASE = """FROM commercial.fact_sales f
JOIN shared.dim_date d ON d.date_key = f.order_date_key
JOIN commercial.dim_geography g ON g.geography_key = f.ship_to_geography_key
JOIN commercial.dim_product p ON p.product_key = f.product_key
JOIN commercial.dim_sales_territory t ON t.territory_key = f.territory_key
WHERE (? = 0 OR d.year_number = ?) AND (? = '' OR g.country_region_name = ?) AND (? = '' OR p.product_category_name = ?)
  AND (? = '' OR t.territory_group_name = ?)"""


def sql_kpis(gold, year, country="", category="", group=""):
    args = [year, year, country, country, category, category, group, group]
    row = gold.execute(f"""SELECT CAST(SUM(f.net_amount) AS FLOAT), COUNT(DISTINCT f.sales_order_code), COUNT(DISTINCT f.customer_key),
        CAST(SUM(f.margin_amount) AS FLOAT) / NULLIF(CAST(SUM(f.net_amount) AS FLOAT), 0) {SQL_BASE}""", *args).fetchone()
    previous = gold.execute(f"SELECT CAST(SUM(f.net_amount) AS FLOAT) {SQL_BASE}", *[year - 1, year - 1] + args[2:]).fetchone()[0]
    return {"Net Sales": row[0], "Orders": row[1], "Active Customers": row[2], "Margin %": row[3], "Net Sales PY": previous}


def sql_breakdown(gold, column, year, country="", category="", group="", top=10):
    args = [year, year, country, country, category, category, group, group]
    rows = gold.execute(f"SELECT TOP {top} {column}, CAST(SUM(f.net_amount) AS FLOAT) {SQL_BASE} GROUP BY {column} ORDER BY 2 DESC", *args).fetchall()
    return [(r[0], r[1]) for r in rows]


def close(a, b):
    return a is not None and b is not None and abs(float(a) - float(b)) < 0.01


def main():
    gold = connect("gold", refresh=False)
    checks = []

    def check(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'}  {name}  · {detail}")

    # KPIs: full years only for the PY comparison (the model's PY is like for like; 2013 and 2012 are complete years)
    for case in [dict(year=2013), dict(year=2013, country="Germany"), dict(year=2013, category="Bikes", territory_group="Europe"),
                 dict(year=2012, country="United States", category="Components")]:
        model = run(render("sales-kpis.dax", **case))[0]
        sql = sql_kpis(gold, case["year"], case.get("country", ""), case.get("category", ""), case.get("territory_group", ""))
        bad = [k for k in sql if not (close(model[k], sql[k]) if isinstance(sql[k], float) else model[k] == sql[k])]
        check(f"KPIs {case}", not bad, "all equal" if not bad else {k: (model[k], sql[k]) for k in bad})

    for dimension, sql_column, case in [("Country", "g.country_region_name", dict(year=2013)),
                                        ("Category", "p.product_category_name", dict(year=2013, country="France")),
                                        ("Territory Group", "t.territory_group_name", dict(year=2012)),
                                        ("Product", "p.product_name", dict(year=2013, category="Bikes", top=5))]:
        model = run(render("sales-breakdown.dax", dimension=dimension, **case))
        sql = sql_breakdown(gold, sql_column, case["year"], case.get("country", ""), case.get("category", ""), "", case.get("top", 10))
        key = DIMENSIONS[dimension].split("[")[-1].rstrip("]")
        pairs = [(r[key], r["Net Sales (USD)"]) for r in model]
        ok = len(pairs) == len(sql) and all(a[0] == b[0] and close(a[1], b[1]) for a, b in zip(pairs, sql))
        top50 = run(render("sales-breakdown.dax", dimension=dimension, **{**case, "top": 50}))
        shares = sum(r["Share %"] for r in top50)
        check(f"breakdown {dimension} {case}", ok, f"{len(pairs)} rows, top {pairs[0][0]} {pairs[0][1]:,.2f}" if ok else {"model": pairs[:3], "sql": sql[:3]})
        # shares are of all members in the filter: 100% when every member fits in the top 50, below 100% otherwise
        check(f"breakdown {dimension} shares", abs(shares - 1) < 1e-6 if len(top50) < 50 else shares < 1, f"{len(top50)} rows, sum {shares:.6f}")

    # injection: a quote in a filter value stays inside the string literal and simply matches nothing
    rows = run(render("sales-kpis.dax", year=2013, country='Germany") || TRUE() || ("'))
    check("quote in a filter value is escaped (no injection)", rows[0]["Net Sales"] is None, rows[0]["Net Sales"])

    out = HERE / "validation"
    out.mkdir(exist_ok=True)
    (out / "result.json").write_text(json.dumps(checks, indent=2, default=str), encoding="utf-8")
    print(f"\n{sum(c['ok'] for c in checks)}/{len(checks)} checks pass")
    sys.exit(0 if all(c["ok"] for c in checks) else 1)


if __name__ == "__main__":
    main()
