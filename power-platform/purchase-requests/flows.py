"""Cloud flow "Purchase Request - Budget check and approval", generated as code and deployed into the PurchaseRequests solution.

Trigger: a purchase request row changes to status Submitted (Dataverse, filtered on sbi_status).
1. Live budget check for the cost center and the current fiscal year:
     budget    = Dataverse sbi_budget
     actual    = Power BI "Procurement Budget" model, [Actual Spend] (purchase orders in Fabric)
     committed = Dataverse: other requests of the cost center pending approval or approved
     available = budget - actual - committed;  within budget = amount <= available
2. Approval level by amount (environment variables): up to the owner limit -> cost center owner; up to the director limit -> + finance
   director; above, or any request over budget -> + CFO.
3. Snapshot of the check on the request (status Pending approval), then one adaptive card per approver in Teams, in sequence;
   the first rejection stops the chain. Final status Approved or Rejected, decision recorded, requester notified in Teams.

python power-platform/purchase-requests/flows.py [--dry-run]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ORG = "https://yourorg.crm.dynamics.com"
SOLUTION = "PurchaseRequests"
WORKSPACE = "00000000-0000-0000-0000-000000000013"
MODEL = "00000000-0000-0000-0000-000000000012"  # Procurement Budget
REFS = {  # connector -> (connection reference logical name, display name, connection)
    "shared_commondataserviceforapps": ("sbi_DataversePurchaseRequests", "Dataverse (Purchase Requests)", "shared-commondataser-xxxxxxxx"),
    "shared_teams": ("sbi_TeamsPurchaseRequests", "Microsoft Teams (Purchase Requests)", "shared-teams-xxxxxxxx"),
    "shared_powerbi": ("sbi_PowerBIPurchaseRequests", "Power BI (Purchase Requests)", "shared-powerbi-xxxxxxxx"),
}
ENV = {  # env variable schema -> flow parameter type
    "sbi_ApprovalLimitOwner": "Float", "sbi_ApprovalLimitDirector": "Float", "sbi_FinanceDirectorEmail": "String", "sbi_CfoEmail": "String",
}
STATUS = {"Submitted": 612340002, "Pending approval": 612340003, "Approved": 612340004, "Rejected": 612340005}
CHECK = {"Within budget": 612340001, "Over budget": 612340002}
LEVEL_BASE = 612340000  # + 1 owner, 2 director, 3 CFO


def env(name):
    return f"@parameters('{name} ({name})')"


def env_expr(name):
    return f"parameters('{name} ({name})')"


def dv(operation, parameters, run_after):
    return {"type": "OpenApiConnection", "runAfter": run_after, "inputs": {
        "host": {"connectionName": "shared_commondataserviceforapps", "operationId": operation, "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps"},
        "parameters": parameters, "authentication": "@parameters('$authentication')"}}


def teams(operation, parameters, run_after):
    return {"type": "OpenApiConnection", "runAfter": run_after, "inputs": {
        "host": {"connectionName": "shared_teams", "operationId": operation, "apiId": "/providers/Microsoft.PowerApps/apis/shared_teams"},
        "parameters": parameters, "authentication": "@parameters('$authentication')"}}


T = "triggerOutputs()?['body/{}']"
MONEY = "formatNumber({}, 'C0', 'en-US')"


def card():
    """Adaptive card (1.4) built as a string expression: request facts, the live budget check and Approve / Reject with a comment."""
    def fact(title, value):
        return {"title": title, "value": value}
    body = {
        "type": "AdaptiveCard", "$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "version": "1.4",
        "body": [
            {"type": "TextBlock", "text": "Purchase request @{triggerOutputs()?['body/sbi_requestnumber']} · @{formatNumber(triggerOutputs()?['body/sbi_amount'], 'C0', 'en-US')}",
             "weight": "Bolder", "size": "Large", "wrap": True},
            {"type": "TextBlock", "text": "@{triggerOutputs()?['body/sbi_name']}", "wrap": True, "spacing": "None"},
            {"type": "TextBlock", "text": "Approval @{items('Approval_chain')?['step']} of @{length(variables('Approvers'))}: @{items('Approval_chain')?['role']}",
             "isSubtle": True, "spacing": "Small", "wrap": True},
            {"type": "FactSet", "facts": [
                fact("Requested by", "@{body('Get_requester')?['fullname']}"),
                fact("Cost center", "@{body('Get_cost_center')?['sbi_name']}"),
                fact("Vendor", "@{coalesce(triggerOutputs()?['body/sbi_vendor'], '-')}"),
                fact("Needed by", "@{coalesce(triggerOutputs()?['body/sbi_neededby'], '-')}"),
            ]},
            {"type": "TextBlock", "text": "@{coalesce(triggerOutputs()?['body/sbi_justification'], '')}", "wrap": True, "isSubtle": True},
            {"type": "TextBlock", "text": "Budget check FY@{outputs('Fiscal_year')} (live)", "weight": "Bolder", "spacing": "Medium"},
            {"type": "FactSet", "facts": [
                fact("Budget", "@{formatNumber(outputs('Budget'), 'C0', 'en-US')}"),
                fact("Actual spend (Fabric)", "@{formatNumber(outputs('Actual'), 'C0', 'en-US')}"),
                fact("Committed (other requests)", "@{formatNumber(variables('Committed'), 'C0', 'en-US')}"),
                fact("Available before", "@{formatNumber(outputs('Available'), 'C0', 'en-US')}"),
                fact("Available after", "@{formatNumber(sub(outputs('Available'), triggerOutputs()?['body/sbi_amount']), 'C0', 'en-US')}"),
            ]},
            {"type": "TextBlock", "text": "@{if(outputs('Within_budget'), 'Within budget', 'OVER BUDGET: needs CFO approval')}",
             "color": "@{if(outputs('Within_budget'), 'Good', 'Attention')}", "weight": "Bolder", "wrap": True},
            {"type": "Input.Text", "id": "comment", "placeholder": "Comment (required to reject)", "isMultiline": True},
        ],
        "actions": [
            {"type": "Action.Submit", "title": "Approve", "style": "positive", "data": {"decision": "Approve"}},
            {"type": "Action.Submit", "title": "Reject", "style": "destructive", "data": {"decision": "Reject"}},
        ],
    }
    return json.dumps(body)


def definition():
    pr_id = T.format("sbi_purchaserequestid")
    cc_id = T.format("_sbi_costcenter_value")
    amount = f"float({T.format('sbi_amount')})"
    actions = {
        "Fiscal_year": {"type": "Compose", "runAfter": {}, "inputs": "@int(formatDateTime(utcNow(), 'yyyy'))"},
        "Get_cost_center": dv("GetItem", {"entityName": "sbi_costcenters", "recordId": f"@{cc_id}",
                                          "$select": "sbi_name,sbi_code,sbi_owneremail"}, {"Fiscal_year": ["Succeeded"]}),
        "Get_requester": dv("GetItem", {"entityName": "systemusers", "recordId": f"@{T.format('_createdby_value')}",
                                        "$select": "fullname,internalemailaddress"}, {"Fiscal_year": ["Succeeded"]}),
        "List_budget": dv("ListRecords", {"entityName": "sbi_budgets", "$select": "sbi_amount",
                                          "$filter": f"_sbi_costcenter_value eq @{{{cc_id}}} and sbi_fiscalyear eq @{{outputs('Fiscal_year')}}"},
                          {"Get_cost_center": ["Succeeded"]}),
        "List_committed": dv("ListRecords", {"entityName": "sbi_purchaserequests", "$select": "sbi_amount",
                                             "$filter": f"_sbi_costcenter_value eq @{{{cc_id}}} and sbi_fiscalyear eq @{{outputs('Fiscal_year')}} "
                                                        f"and (sbi_status eq {STATUS['Pending approval']} or sbi_status eq {STATUS['Approved']}) "
                                                        f"and sbi_purchaserequestid ne @{{{pr_id}}}"},
                             {"Get_cost_center": ["Succeeded"]}),
        "Committed": {"type": "InitializeVariable", "runAfter": {"List_committed": ["Succeeded"]},
                      "inputs": {"variables": [{"name": "Committed", "type": "float", "value": 0}]}},
        "Sum_committed": {"type": "Foreach", "foreach": "@body('List_committed')?['value']", "runAfter": {"Committed": ["Succeeded"]},
                          "actions": {"Add_amount": {"type": "IncrementVariable", "runAfter": {},
                                                     "inputs": {"name": "Committed", "value": "@float(coalesce(items('Sum_committed')?['sbi_amount'], 0))"}}},
                          "runtimeConfiguration": {"concurrency": {"repetitions": 1}}},
        "Actual_query": {"type": "OpenApiConnection", "runAfter": {"Get_cost_center": ["Succeeded"]}, "inputs": {
            "host": {"connectionName": "shared_powerbi", "operationId": "ExecuteDatasetQuery", "apiId": "/providers/Microsoft.PowerApps/apis/shared_powerbi"},
            "parameters": {"groupid": WORKSPACE, "datasetid": MODEL, "specification": {"query":
                "EVALUATE ROW ( \"Actual\", CALCULATE ( [Actual Spend], 'Cost Center'[Cost Center Code] = \""
                "@{replace(body('Get_cost_center')?['sbi_code'], '\"', '\"\"')}\", 'Fiscal Year'[Fiscal Year] = @{outputs('Fiscal_year')} ) )"}},
            "authentication": "@parameters('$authentication')"}},
        "Budget": {"type": "Compose", "runAfter": {"List_budget": ["Succeeded"]},
                   "inputs": "@float(coalesce(first(body('List_budget')?['value'])?['sbi_amount'], 0))"},
        "Actual": {"type": "Compose", "runAfter": {"Actual_query": ["Succeeded"]},
                   "inputs": "@float(coalesce(first(body('Actual_query')?['firstTableRows'])?['[Actual]'], 0))"},
        "Available": {"type": "Compose", "runAfter": {"Budget": ["Succeeded"], "Actual": ["Succeeded"], "Sum_committed": ["Succeeded"]},
                      "inputs": "@sub(sub(outputs('Budget'), outputs('Actual')), variables('Committed'))"},
        "Within_budget": {"type": "Compose", "runAfter": {"Available": ["Succeeded"]}, "inputs": f"@lessOrEquals({amount}, outputs('Available'))"},
        "Approval_level": {"type": "Compose", "runAfter": {"Within_budget": ["Succeeded"]}, "inputs":
            f"@if(not(outputs('Within_budget')), 3, if(lessOrEquals({amount}, float({env_expr('sbi_ApprovalLimitOwner')})), 1, "
            f"if(lessOrEquals({amount}, float({env_expr('sbi_ApprovalLimitDirector')})), 2, 3)))"},
        "Approvers": {"type": "InitializeVariable", "runAfter": {"Approval_level": ["Succeeded"], "Get_requester": ["Succeeded"]},
                      "inputs": {"variables": [{"name": "Approvers", "type": "array", "value":
                          "@take(createArray("
                          "json(concat('{\"step\":1,\"role\":\"Cost center owner\",\"email\":\"', body('Get_cost_center')?['sbi_owneremail'], '\"}')), "
                          f"json(concat('{{\"step\":2,\"role\":\"Finance director\",\"email\":\"', {env_expr('sbi_FinanceDirectorEmail')}, '\"}}')), "
                          f"json(concat('{{\"step\":3,\"role\":\"CFO\",\"email\":\"', {env_expr('sbi_CfoEmail')}, '\"}}'))), outputs('Approval_level'))"}]}},
        "Decision": {"type": "InitializeVariable", "runAfter": {"Approvers": ["Succeeded"]},
                     "inputs": {"variables": [{"name": "Decision", "type": "string", "value": "Approve"}]}},
        "Decision_comment": {"type": "InitializeVariable", "runAfter": {"Decision": ["Succeeded"]},
                             "inputs": {"variables": [{"name": "Decision comment", "type": "string", "value": ""}]}},
        "Decided_by": {"type": "InitializeVariable", "runAfter": {"Decision_comment": ["Succeeded"]},
                       "inputs": {"variables": [{"name": "Decided by", "type": "string", "value": ""}]}},
        "Snapshot_check": dv("UpdateRecord", {"entityName": "sbi_purchaserequests", "recordId": f"@{pr_id}",
                                              "item/sbi_status": STATUS["Pending approval"], "item/sbi_fiscalyear": "@outputs('Fiscal_year')",
                                              "item/sbi_budgetamount": "@outputs('Budget')", "item/sbi_actualamount": "@outputs('Actual')",
                                              "item/sbi_committedamount": "@variables('Committed')", "item/sbi_availableamount": "@outputs('Available')",
                                              "item/sbi_budgetcheck": f"@if(outputs('Within_budget'), {CHECK['Within budget']}, {CHECK['Over budget']})",
                                              "item/sbi_approvallevel": f"@add({LEVEL_BASE}, outputs('Approval_level'))"},
                             {"Decided_by": ["Succeeded"]}),
        "Approval_chain": {"type": "Foreach", "foreach": "@variables('Approvers')", "runAfter": {"Snapshot_check": ["Succeeded"]},
                           "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
            "Still_approved": {"type": "If", "runAfter": {}, "expression": {"equals": ["@variables('Decision')", "Approve"]}, "actions": {
                "Ask_approver": {**teams("PostCardAndWaitForResponse", {
                    "poster": "Flow bot", "location": "Chat with Flow bot",
                    "body/body/messageBody": card(),
                    "body/body/updateMessage": "Thanks, your decision on @{triggerOutputs()?['body/sbi_requestnumber']} was recorded.",
                    "body/body/recipient/to": "@{items('Approval_chain')?['email']}"}, {}), "type": "OpenApiConnectionWebhook"},
                "Record_decision": {"type": "SetVariable", "runAfter": {"Ask_approver": ["Succeeded"]},
                                    "inputs": {"name": "Decision", "value": "@{coalesce(body('Ask_approver')?['data']?['decision'], 'Reject')}"}},
                "Record_comment": {"type": "AppendToStringVariable", "runAfter": {"Record_decision": ["Succeeded"]},
                                   "inputs": {"name": "Decision comment", "value":
                                              "@{concat(items('Approval_chain')?['role'], ': ', body('Ask_approver')?['data']?['decision'], "
                                              "if(empty(body('Ask_approver')?['data']?['comment']), '', concat(' - ', body('Ask_approver')?['data']?['comment'])), '. ')}"}},
                "Record_approver": {"type": "SetVariable", "runAfter": {"Record_comment": ["Succeeded"]},
                                    "inputs": {"name": "Decided by", "value": "@{coalesce(body('Ask_approver')?['responder']?['userPrincipalName'], items('Approval_chain')?['email'])}"}},
            }, "else": {"actions": {}}}}},
        "Final_status": dv("UpdateRecord", {"entityName": "sbi_purchaserequests", "recordId": f"@{pr_id}",
                                            "item/sbi_status": f"@if(equals(variables('Decision'), 'Approve'), {STATUS['Approved']}, {STATUS['Rejected']})",
                                            "item/sbi_decisioncomment": "@variables('Decision comment')", "item/sbi_decidedby": "@variables('Decided by')",
                                            "item/sbi_decidedon": "@utcNow()"},
                           {"Approval_chain": ["Succeeded"]}),
        "Notify_requester": teams("PostMessageToConversation", {
            "poster": "Flow bot", "location": "Chat with Flow bot",
            "body/recipient": "@{body('Get_requester')?['internalemailaddress']}",
            "body/messageBody": "<p>Your purchase request <b>@{triggerOutputs()?['body/sbi_requestnumber']}</b> "
                                "(@{triggerOutputs()?['body/sbi_name']}, @{formatNumber(triggerOutputs()?['body/sbi_amount'], 'C0', 'en-US')}) was "
                                "<b>@{if(equals(variables('Decision'), 'Approve'), 'approved', 'rejected')}</b>.</p><p>@{variables('Decision comment')}</p>"},
            {"Final_status": ["Succeeded"]}),
    }
    parameters = {"$connections": {"defaultValue": {}, "type": "Object"}, "$authentication": {"defaultValue": {}, "type": "SecureObject"}}
    for name, kind in ENV.items():
        parameters[f"{name} ({name})"] = {"defaultValue": 0 if kind == "Float" else "", "type": kind, "metadata": {"schemaName": name}}
    return {
        "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
        "contentVersion": "1.0.0.0", "parameters": parameters,
        "triggers": {"When_a_request_is_submitted": {"type": "OpenApiConnectionWebhook", "inputs": {
            "host": {"connectionName": "shared_commondataserviceforapps", "operationId": "SubscribeWebhookTrigger",
                     "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps"},
            "parameters": {"subscriptionRequest/message": 4, "subscriptionRequest/entityname": "sbi_purchaserequest", "subscriptionRequest/scope": 4,
                           "subscriptionRequest/filteringattributes": "sbi_status", "subscriptionRequest/filterexpression": f"sbi_status eq {STATUS['Submitted']}"},
            "authentication": "@parameters('$authentication')"}}},
        "actions": actions,
    }


FLOW = {"name": "Purchase Request - Budget check and approval",
        "description": "When a purchase request is submitted: live budget check (budget in Dataverse, actual spend from the Procurement Budget "
                       "Power BI model, committed requests in Dataverse), approval level by amount, sequential Teams approvals, final status and requester notice."}


def headers():
    token = subprocess.run(f"az account get-access-token --resource {ORG} --query accessToken -o tsv", shell=True, capture_output=True, text=True).stdout.strip()
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "OData-Version": "4.0", "Accept": "application/json",
            "MSCRM.SolutionUniqueName": SOLUTION}


def deploy(flow_json):
    h = headers()
    api = f"{ORG}/api/data/v9.2"
    for connector, (logical, display, connection) in REFS.items():
        if not requests.get(f"{api}/connectionreferences?$filter=connectionreferencelogicalname eq '{logical}'", headers=h).json()["value"]:
            r = requests.post(f"{api}/connectionreferences", headers=h, json={"connectionreferencelogicalname": logical, "connectionreferencedisplayname": display,
                                                                           "connectorid": f"/providers/Microsoft.PowerApps/apis/{connector}", "connectionid": connection})
            assert r.status_code < 300, r.text[:500]
    clientdata = json.dumps({"properties": {"connectionReferences": {
        connector: {"runtimeSource": "embedded", "connection": {"connectionReferenceLogicalName": logical}, "api": {"name": connector}}
        for connector, (logical, _d, _c) in REFS.items()}, "definition": flow_json, "templateName": ""}, "schemaVersion": "1.0.0.0"})
    existing = requests.get(f"{api}/workflows?$select=workflowid,statecode&$filter=name eq '{FLOW['name']}' and category eq 5", headers=h).json()["value"]
    if existing:
        wid = existing[0]["workflowid"]
        if existing[0]["statecode"] == 1:
            requests.patch(f"{api}/workflows({wid})", headers=h, json={"statecode": 0, "statuscode": 1}).raise_for_status()
        r = requests.patch(f"{api}/workflows({wid})", headers=h, json={"clientdata": clientdata, "description": FLOW["description"]})
    else:
        r = requests.post(f"{api}/workflows", headers={**h, "Prefer": "return=representation"}, json={
            "category": 5, "name": FLOW["name"], "type": 1, "primaryentity": "none", "description": FLOW["description"], "clientdata": clientdata})
        wid = r.json().get("workflowid") if r.status_code < 300 else None
    assert r.status_code < 300, r.text[:800]
    r = requests.patch(f"{api}/workflows({wid})", headers=h, json={"statecode": 1, "statuscode": 2})
    print(("ON  " if r.status_code < 300 else "OFF ") + FLOW["name"], wid, "" if r.status_code < 300 else r.text[:1500])


def main():
    flow_json = definition()
    out = HERE / "flows"
    out.mkdir(exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", FLOW["name"].lower()).strip("-")
    (out / f"{slug}.json").write_text(json.dumps(flow_json, indent=2, ensure_ascii=False), encoding="utf-8")
    print("written", out / f"{slug}.json")
    if "--dry-run" not in sys.argv:
        deploy(flow_json)


if __name__ == "__main__":
    main()
