"""Agent flows of the Sales Insights agent, generated from dax/*.dax (the same templates tools.py validates) and deployed into
the SalesInsightsAgent solution of the Portfolio environment through the Dataverse Web API (solution-aware, with connection references).

Each flow: trigger "When an agent calls the flow" → sanitize inputs → render DAX → Power BI "Run a query against a dataset"
→ "Respond to the agent" with the rows as JSON. User text only ever lands inside DAX string literals (quotes doubled, 100 chars);
the dimension of the breakdown is mapped from a fixed list, never taken from the user.

python power-platform/sales-insights-agent/flows.py            # write flows/*.json and deploy
python power-platform/sales-insights-agent/flows.py --dry-run  # write flows/*.json only
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ORG = "https://yourorg.crm.dynamics.com"
SOLUTION = "SalesInsightsAgent"
WORKSPACE = "00000000-0000-0000-0000-000000000013"
MODEL = "00000000-0000-0000-0000-000000000004"
POWERBI_CONNECTION = "shared-powerbi-xxxxxxxx"
REF = "sbi_PowerBISalesInsights"
sys.path.insert(0, str(HERE))
from tools import DIMENSIONS  # noqa: E402

TEXT_FILTERS = {  # placeholder -> (input key, title, description)
    "COUNTRY": ("country", "Country", "Ship-to country to filter on, e.g. United States, Germany. Leave empty for all countries."),
    "CATEGORY": ("category", "Category", "Product category: Bikes, Components, Clothing or Accessories. Leave empty for all."),
    "TERRITORY_GROUP": ("territory_group", "Territory group", "Sales territory group: North America, Europe or Pacific. Leave empty for all."),
}
YEAR = ("year", "Year", "Order year (2011 to 2014; 2014 has January to June only). Use 0 for all years.")


def template(name):
    lines = (HERE / "dax" / name).read_text(encoding="utf-8").splitlines()
    return "\n".join(line for line in lines if not line.startswith("//")).strip()


def text_expr(key):
    return f"replace(take(trim(coalesce(triggerBody()?['{key}'], '')), 100), '\"', '\"\"')"


def render_expr(dax, extra=()):
    expr = "variables('DAX template')"
    pairs = [("{{YEAR}}", f"string(int(coalesce(triggerBody()?['{YEAR[0]}'], 0)))")]
    pairs += [("{{" + p + "}}", text_expr(k)) for p, (k, _, _) in TEXT_FILTERS.items()]
    pairs += list(extra)
    for placeholder, value in pairs:
        expr = f"replace({expr}, '{placeholder}', {value})"
    return "@" + expr


def schema(extra_props=None):
    props = {YEAR[0]: {"title": YEAR[1], "description": YEAR[2], "type": "number", "x-ms-content-hint": "NUMBER", "x-ms-dynamically-added": True}}
    for key, title, description in TEXT_FILTERS.values():
        props[key] = {"title": title, "description": description, "type": "string", "x-ms-content-hint": "TEXT", "x-ms-dynamically-added": True}
    props.update(extra_props or {})
    return {"type": "object", "properties": props, "required": []}


def definition(dax_file, render, inputs, description, guard=None):
    run_after_template = {"DAX_template": ["Succeeded"]}
    actions = {
        "DAX_template": {"type": "InitializeVariable", "runAfter": {},
                         "inputs": {"variables": [{"name": "DAX template", "type": "string", "value": template(dax_file)}]}},
        "Render_DAX": {"type": "Compose", "runAfter": run_after_template, "inputs": render},
        "Run_query": {
            "type": "OpenApiConnection", "runAfter": {"Render_DAX": ["Succeeded"]},
            "inputs": {"host": {"connectionName": "shared_powerbi", "operationId": "ExecuteDatasetQuery", "apiId": "/providers/Microsoft.PowerApps/apis/shared_powerbi"},
                       "parameters": {"groupid": WORKSPACE, "datasetid": MODEL,
                                      "specification": {"query": "@{outputs('Render_DAX')}"}},
                       "authentication": "@parameters('$authentication')"}},
        "Respond_to_the_agent": {
            "type": "Response", "kind": "Skills", "runAfter": {"Run_query": ["Succeeded"]},
            "inputs": {"statusCode": 200, "schema": {"type": "object", "properties": {
                "rows": {"title": "Rows", "type": "string", "x-ms-dynamically-added": True},
                "query": {"title": "Query", "type": "string", "x-ms-dynamically-added": True}}},
                "body": {"rows": "@{string(coalesce(body('Run_query')?['firstTableRows'], body('Run_query')?['results']?[0]?['tables']?[0]?['rows'], body('Run_query')))}",
                         "query": "@{outputs('Render_DAX')}"}}},
        "Respond_with_error": {
            "type": "Response", "kind": "Skills", "runAfter": {"Run_query": ["Failed", "TimedOut"]},
            "inputs": {"statusCode": 200, "schema": {"type": "object", "properties": {
                "rows": {"title": "Rows", "type": "string", "x-ms-dynamically-added": True},
                "query": {"title": "Query", "type": "string", "x-ms-dynamically-added": True}}},
                "body": {"rows": "ERROR: the Power BI query failed. Tell the user the numbers are unavailable right now; do not estimate.",
                         "query": "@{outputs('Render_DAX')}"}}},
    }
    if guard:  # breakdown: refuse an unknown dimension before any query runs
        actions["Dimension_map"] = {"type": "Compose", "runAfter": {}, "inputs": DIMENSIONS}
        actions["DAX_template"]["runAfter"] = {"Dimension_map": ["Succeeded"]}
        actions["Check_dimension"] = {
            "type": "If", "runAfter": {"DAX_template": ["Succeeded"]},
            "expression": {"equals": [f"@empty(outputs('Dimension_map')?[coalesce(triggerBody()?['dimension'], 'Country')])", True]},
            "actions": {"Unknown_dimension": {"type": "Response", "kind": "Skills", "runAfter": {},
                        "inputs": {"statusCode": 200, "schema": actions["Respond_to_the_agent"]["inputs"]["schema"],
                                   "body": {"rows": f"ERROR: unknown dimension. Use one of: {', '.join(DIMENSIONS)}.", "query": ""}}},
                        "Stop": {"type": "Terminate", "runAfter": {"Unknown_dimension": ["Succeeded"]}, "inputs": {"runStatus": "Succeeded"}}},
            "else": {"actions": {}}}
        actions["Render_DAX"]["runAfter"] = {"Check_dimension": ["Succeeded"]}
    return {
        "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
        "contentVersion": "1.0.0.0",
        "parameters": {"$connections": {"defaultValue": {}, "type": "Object"}, "$authentication": {"defaultValue": {}, "type": "SecureObject"}},
        # the trigger description is what the agent reads to pick the tool (max 256 characters); the long text goes on the workflow
        "triggers": {"manual": {"type": "Request", "kind": "Skills", "description": description[:256].rsplit(" ", 1)[0] if len(description) > 256 else description,
                                "inputs": {"schema": inputs}}},
        "actions": actions,
    }


FLOWS = [
    {"name": "Sales Insights - Get sales KPIs",
     "description": "Returns the sales KPIs of the Commercial Sales Power BI model for a year and optional country, category and territory group: "
                    "net sales, previous year (same months), change %, orders, average order value, margin %, active customers, customer base, "
                    "positivation %, new customers, online sales % and the first and last sale date.",
     "definition": lambda d: definition("sales-kpis.dax", render_expr("sales-kpis.dax"), schema(), d)},
    {"name": "Sales Insights - Get sales breakdown",
     "description": "Ranks net sales by one dimension (Country, Territory Group, Category, Subcategory, Product, Sales Person, Customer or Month) "
                    "with previous year, change %, share %, orders and margin %, for a year and optional filters; returns the top N rows.",
     "definition": lambda d: definition(
         "sales-breakdown.dax",
         render_expr("sales-breakdown.dax", extra=[
             ("{{DIMENSION}}", "outputs('Dimension_map')?[coalesce(triggerBody()?['dimension'], 'Country')]"),
             ("{{TOP}}", "string(max(1, min(50, int(coalesce(triggerBody()?['top'], 10)))))")]),
         schema({"dimension": {"title": "Dimension", "description": "What to rank by: " + ", ".join(DIMENSIONS) + ".", "type": "string",
                               "x-ms-content-hint": "TEXT", "x-ms-dynamically-added": True},
                 "top": {"title": "Top", "description": "How many rows to return, 1 to 50 (default 10).", "type": "number",
                         "x-ms-content-hint": "NUMBER", "x-ms-dynamically-added": True}}),
         d, guard=True)},
]


def headers():
    token = subprocess.run(f"az account get-access-token --resource {ORG} --query accessToken -o tsv", shell=True, capture_output=True, text=True).stdout.strip()
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "OData-Version": "4.0", "Accept": "application/json",
            "MSCRM.SolutionUniqueName": SOLUTION}


def deploy(flows):
    h = headers()
    api = f"{ORG}/api/data/v9.2"
    refs = requests.get(f"{api}/connectionreferences?$filter=connectionreferencelogicalname eq '{REF}'", headers=h).json()["value"]
    if not refs:
        r = requests.post(f"{api}/connectionreferences", headers=h, json={
            "connectionreferencelogicalname": REF, "connectionreferencedisplayname": "Power BI (Sales Insights)",
            "connectorid": "/providers/Microsoft.PowerApps/apis/shared_powerbi", "connectionid": POWERBI_CONNECTION})
        assert r.status_code < 300, r.text[:600]
    for flow in flows:
        clientdata = json.dumps({"properties": {
            "connectionReferences": {"shared_powerbi": {"runtimeSource": "embedded", "connection": {"connectionReferenceLogicalName": REF},
                                                        "api": {"name": "shared_powerbi"}}},
            "definition": flow["json"], "templateName": ""}, "schemaVersion": "1.0.0.0"})
        existing = requests.get(f"{api}/workflows?$select=workflowid,statecode&$filter=name eq '{flow['name']}' and category eq 5", headers=h).json()["value"]
        if existing:
            wid = existing[0]["workflowid"]
            if existing[0]["statecode"] == 1:
                requests.patch(f"{api}/workflows({wid})", headers=h, json={"statecode": 0, "statuscode": 1}).raise_for_status()
            r = requests.patch(f"{api}/workflows({wid})", headers=h, json={"clientdata": clientdata, "description": flow["description"]})
        else:
            r = requests.post(f"{api}/workflows", headers={**h, "Prefer": "return=representation"}, json={
                "category": 5, "name": flow["name"], "type": 1, "primaryentity": "none", "description": flow["description"], "clientdata": clientdata})
            wid = r.json().get("workflowid") if r.status_code < 300 else None
        assert r.status_code < 300, r.text[:800]
        r = requests.patch(f"{api}/workflows({wid})", headers=h, json={"statecode": 1, "statuscode": 2})
        print(("ON  " if r.status_code < 300 else "OFF ") + flow["name"], wid, "" if r.status_code < 300 else r.text[:500])


def main():
    out = HERE / "flows"
    out.mkdir(exist_ok=True)
    for flow in FLOWS:
        flow["json"] = flow["definition"](flow["description"])
        slug = re.sub(r"[^a-z0-9]+", "-", flow["name"].lower()).strip("-")
        (out / f"{slug}.json").write_text(json.dumps(flow["json"], indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(FLOWS)} flow definitions written to {out.relative_to(HERE.parents[1])}")
    if "--dry-run" not in sys.argv:
        deploy(FLOWS)


if __name__ == "__main__":
    main()
