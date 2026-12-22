"""Dataverse schema of the Purchase Requests solution (Portfolio environment), created idempotently through the Web API.

Tables (publisher prefix sbi, solution PurchaseRequests, change tracking on for Link to Fabric):
- sbi_costcenter      Cost Center: code (alternate key), spend category, owner email
- sbi_budget          Budget: cost center, fiscal year, amount (USD)
- sbi_purchaserequest Purchase Request: request number (autonumber), cost center, amount, vendor, justification, needed by,
                      status, budget check, approval level, budget snapshot at submission, decision
Environment variables: approval limits and approver emails (no person or threshold hard-coded in flows).

python power-platform/purchase-requests/dataverse.py
"""
import subprocess
import time

import requests

ORG = "https://yourorg.crm.dynamics.com"
API = f"{ORG}/api/data/v9.2"
SOLUTION = "PurchaseRequests"
LCID = 1033


def headers():
    token = subprocess.run(f"az account get-access-token --resource {ORG} --query accessToken -o tsv", shell=True, capture_output=True, text=True).stdout.strip()
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "OData-Version": "4.0", "OData-MaxVersion": "4.0",
            "Accept": "application/json", "MSCRM.SolutionUniqueName": SOLUTION}


H = headers()


def label(text):
    return {"@odata.type": "Microsoft.Dynamics.CRM.Label", "LocalizedLabels": [{"@odata.type": "Microsoft.Dynamics.CRM.LocalizedLabel", "Label": text, "LanguageCode": LCID}]}


def call(method, path, body=None, ok=(200, 201, 204)):
    r = requests.request(method, f"{API}/{path}", headers=H, json=body)
    if r.status_code not in ok:
        raise RuntimeError(f"{method} {path}: {r.status_code} {r.text[:800]}")
    return r


def exists(path):
    return requests.get(f"{API}/{path}", headers=H).status_code == 200


def ensure_solution():
    if requests.get(f"{API}/solutions?$filter=uniquename eq '{SOLUTION}'", headers=H).json()["value"]:
        return
    publisher = requests.get(f"{API}/publishers?$filter=uniquename eq 'startbiai'", headers=H).json()["value"][0]["publisherid"]
    plain = {k: v for k, v in H.items() if k != "MSCRM.SolutionUniqueName"}  # the solution cannot be created inside itself
    r = requests.post(f"{API}/solutions", headers=plain, json={
        "uniquename": SOLUTION, "friendlyname": "Purchase Requests", "version": "1.0.0.0",
        "description": "Purchase requests with live budget check, Teams approvals by amount and budget vs actual in Power BI",
        "publisherid@odata.bind": f"/publishers({publisher})"})
    assert r.status_code < 300, r.text[:500]
    print("solution", SOLUTION)


def string(schema, name, length=100, required=False, description=""):
    return {"@odata.type": "Microsoft.Dynamics.CRM.StringAttributeMetadata", "SchemaName": schema, "MaxLength": length,
            "DisplayName": label(name), "Description": label(description), "FormatName": {"Value": "Text"},
            "RequiredLevel": {"Value": "ApplicationRequired" if required else "None"}}


def memo(schema, name, description=""):
    return {"@odata.type": "Microsoft.Dynamics.CRM.MemoAttributeMetadata", "SchemaName": schema, "MaxLength": 4000,
            "DisplayName": label(name), "Description": label(description), "Format": "TextArea", "RequiredLevel": {"Value": "None"}}


def decimal(schema, name, required=False, description=""):
    return {"@odata.type": "Microsoft.Dynamics.CRM.DecimalAttributeMetadata", "SchemaName": schema, "Precision": 2, "MinValue": 0,
            "MaxValue": 100000000000, "DisplayName": label(name), "Description": label(description),
            "RequiredLevel": {"Value": "ApplicationRequired" if required else "None"}}


def integer(schema, name, required=False, description=""):
    return {"@odata.type": "Microsoft.Dynamics.CRM.IntegerAttributeMetadata", "SchemaName": schema, "MinValue": 2000, "MaxValue": 2100,
            "Format": "None", "DisplayName": label(name), "Description": label(description),
            "RequiredLevel": {"Value": "ApplicationRequired" if required else "None"}}


def date(schema, name, description="", time_too=False):
    return {"@odata.type": "Microsoft.Dynamics.CRM.DateTimeAttributeMetadata", "SchemaName": schema,
            "Format": "DateAndTime" if time_too else "DateOnly", "DateTimeBehavior": {"Value": "UserLocal" if time_too else "DateOnly"},
            "DisplayName": label(name), "Description": label(description), "RequiredLevel": {"Value": "None"}}


def choice(schema, name, options, default=None, description=""):
    return {"@odata.type": "Microsoft.Dynamics.CRM.PicklistAttributeMetadata", "SchemaName": schema, "DisplayName": label(name),
            "Description": label(description), "RequiredLevel": {"Value": "None"}, "DefaultFormValue": default if default is not None else -1,
            "OptionSet": {"@odata.type": "Microsoft.Dynamics.CRM.OptionSetMetadata", "IsGlobal": False, "OptionSetType": "Picklist",
                          "Options": [{"Value": 61234_0000 + v, "Label": label(t)} for v, t in options]}}


def table(schema, name, plural, primary, description, attributes):
    logical = schema.lower()
    if exists(f"EntityDefinitions(LogicalName='{logical}')"):
        print("table exists", logical)
    else:
        call("POST", "EntityDefinitions", {
            "@odata.type": "Microsoft.Dynamics.CRM.EntityMetadata", "SchemaName": schema, "DisplayName": label(name),
            "DisplayCollectionName": label(plural), "Description": label(description), "OwnershipType": "UserOwned",
            "HasActivities": False, "HasNotes": False, "IsActivity": False, "ChangeTrackingEnabled": True,
            "Attributes": [{**string(f"sbi_Name", primary, 200, True), "IsPrimaryName": True}]})
        print("table created", logical)
    for attribute in attributes:
        if exists(f"EntityDefinitions(LogicalName='{logical}')/Attributes(LogicalName='{attribute['SchemaName'].lower()}')"):
            continue
        call("POST", f"EntityDefinitions(LogicalName='{logical}')/Attributes", attribute)
        print("  column", attribute["SchemaName"])


def lookup(referencing, referenced, schema, name, description=""):
    rel = f"sbi_{referenced}_{referencing}"
    if exists(f"RelationshipDefinitions(SchemaName='{rel}')"):
        return
    call("POST", "RelationshipDefinitions", {
        "@odata.type": "Microsoft.Dynamics.CRM.OneToManyRelationshipMetadata", "SchemaName": rel,
        "ReferencedEntity": referenced, "ReferencingEntity": referencing,
        "CascadeConfiguration": {"Assign": "NoCascade", "Delete": "Restrict", "Merge": "NoCascade", "Reparent": "NoCascade", "Share": "NoCascade", "Unshare": "NoCascade"},
        "Lookup": {"@odata.type": "Microsoft.Dynamics.CRM.LookupAttributeMetadata", "SchemaName": schema, "DisplayName": label(name),
                   "Description": label(description), "RequiredLevel": {"Value": "ApplicationRequired"}}})
    print("  lookup", schema)


def alternate_key(entity, schema, name, columns):
    if requests.get(f"{API}/EntityDefinitions(LogicalName='{entity}')/Keys?$filter=SchemaName eq '{schema}'", headers=H).json()["value"]:
        return
    call("POST", f"EntityDefinitions(LogicalName='{entity}')/Keys", {"SchemaName": schema, "DisplayName": label(name), "KeyAttributes": columns})
    print("  key", schema)


def autonumber(entity, column, fmt):
    r = requests.get(f"{API}/EntityDefinitions(LogicalName='{entity}')/Attributes(LogicalName='{column}')/Microsoft.Dynamics.CRM.StringAttributeMetadata?$select=AutoNumberFormat,MetadataId", headers=H).json()
    if r.get("AutoNumberFormat") == fmt:
        return
    body = {**string(column.replace("sbi_", "sbi_"), "Request Number", 20), "AutoNumberFormat": fmt, "SchemaName": "sbi_RequestNumber", "MetadataId": r["MetadataId"]}
    rr = requests.put(f"{API}/EntityDefinitions(LogicalName='{entity}')/Attributes(LogicalName='{column}')", headers={**H, "MSCRM.MergeLabels": "true"}, json=body)
    assert rr.status_code < 300, rr.text[:500]
    print("  autonumber", fmt)


def env_variable(schema, name, kind, value, description):
    found = requests.get(f"{API}/environmentvariabledefinitions?$filter=schemaname eq '{schema}'&$select=environmentvariabledefinitionid", headers=H).json()["value"]
    if found:
        return
    r = call("POST", "environmentvariabledefinitions", {"schemaname": schema, "displayname": name, "type": kind, "defaultvalue": str(value), "description": description})
    print("  env var", schema)


STATUS = [(1, "Draft"), (2, "Submitted"), (3, "Pending approval"), (4, "Approved"), (5, "Rejected"), (6, "Cancelled")]
LEVEL = [(1, "Cost center owner"), (2, "Finance director"), (3, "CFO")]
CHECK = [(1, "Within budget"), (2, "Over budget")]


def main():
    ensure_solution()
    table("sbi_CostCenter", "Cost Center", "Cost Centers", "Name", "Budget-holding unit. Spend category maps purchase orders (actuals) to the cost center.", [
        string("sbi_Code", "Code", 20, True, "Cost center code, e.g. CC-110."),
        string("sbi_SpendCategory", "Spend Category", 100, False, "Product category whose purchase orders count as this cost center's actuals (Raw materials, Components, Accessories, Clothing)."),
        string("sbi_OwnerEmail", "Owner Email", 200, True, "Cost center owner: first approver of its purchase requests."),
    ])
    alternate_key("sbi_costcenter", "sbi_costcenter_code", "Code", ["sbi_code"])
    table("sbi_Budget", "Budget", "Budgets", "Name", "Annual budget of a cost center.", [
        integer("sbi_FiscalYear", "Fiscal Year", True), decimal("sbi_Amount", "Amount (USD)", True, "Approved annual budget in USD."),
    ])
    lookup("sbi_budget", "sbi_costcenter", "sbi_CostCenter", "Cost Center")
    table("sbi_PurchaseRequest", "Purchase Request", "Purchase Requests", "Title", "Request to buy goods or services, checked against the cost center budget and approved by amount.", [
        string("sbi_RequestNumber", "Request Number", 20),
        decimal("sbi_Amount", "Amount (USD)", True), string("sbi_Vendor", "Vendor", 200),
        memo("sbi_Justification", "Justification"), date("sbi_NeededBy", "Needed By"),
        integer("sbi_FiscalYear", "Fiscal Year", False, "Fiscal year whose budget the request consumes (set on submission)."),
        choice("sbi_Status", "Status", STATUS, 61234_0001), choice("sbi_ApprovalLevel", "Approval Level", LEVEL),
        choice("sbi_BudgetCheck", "Budget Check", CHECK),
        decimal("sbi_BudgetAmount", "Budget at Submission (USD)"), decimal("sbi_ActualAmount", "Actual at Submission (USD)", description="Purchase orders already posted (Fabric)."),
        decimal("sbi_CommittedAmount", "Committed at Submission (USD)", description="Other requests pending or approved (Dataverse)."),
        decimal("sbi_AvailableAmount", "Available at Submission (USD)", description="Budget minus actual minus committed, before this request."),
        memo("sbi_DecisionComment", "Decision Comment"), date("sbi_DecidedOn", "Decided On", time_too=True), string("sbi_DecidedBy", "Decided By", 200),
    ])
    lookup("sbi_purchaserequest", "sbi_costcenter", "sbi_CostCenter", "Cost Center")
    autonumber("sbi_purchaserequest", "sbi_requestnumber", "PR-{SEQNUM:5}")
    me = requests.get(f"{API}/WhoAmI", headers=H).json()["UserId"]
    email = requests.get(f"{API}/systemusers({me})?$select=internalemailaddress", headers=H).json()["internalemailaddress"]
    env_variable("sbi_ApprovalLimitOwner", "Approval limit: cost center owner (USD)", 100000001, 5000, "Up to this amount the cost center owner approves alone.")
    env_variable("sbi_ApprovalLimitDirector", "Approval limit: finance director (USD)", 100000001, 50000, "Up to this amount the finance director approves after the owner; above it, the CFO too.")
    env_variable("sbi_FinanceDirectorEmail", "Finance director email", 100000000, email, "Second approver.")
    env_variable("sbi_CfoEmail", "CFO email", 100000000, email, "Third approver; also approves any over-budget request.")
    call("POST", "PublishAllXml", {})
    print("published")


if __name__ == "__main__":
    main()
