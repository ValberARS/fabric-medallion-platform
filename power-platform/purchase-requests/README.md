# Purchase Requests With Live Budget Check: Power Apps + Teams Approvals + Power BI

A requester asks to buy something, sees the cost center's live budget while typing, and submits. A Power Automate flow repeats the
budget check, routes the request through tiered approvals in Teams, and writes the decision back. Budget, actuals and requests land in
the Fabric medallion so Power BI can show budget vs actual.

```
Power App (Code App, React)            Power Automate                         Fabric / Power BI
  New request + live budget  ──create──▶ Dataverse trigger (status=Submitted)
  My requests                            budget  ← Dataverse sbi_budget
        │                                actual  ← Power BI "Procurement Budget"  ◀── Gold procurement (AdventureWorks POs)
        │ actual spend (same DAX)        committed ← pending + approved requests
        └──────────────────────────────▶ snapshot → approval chain (Teams cards) → final status → notify requester
                                                         │
                     Dataverse ── Link to Fabric ──▶ Bronze shortcuts ──▶ Silver ──▶ Gold ──▶ Procurement Budget model
```

## Pieces

| Piece | Where | What it does |
|---|---|---|
| Dataverse schema | `dataverse.py` | Tables `sbi_costcenter`, `sbi_budget`, `sbi_purchaserequest` (autonumber `PR-01000`), choices, environment variables for approval limits and approvers |
| Seed | `seed.py` | 5 cost centers and FY2025/FY2026 budgets sized against AdventureWorks purchasing actuals |
| Approval flow | `flows.py` → `flows/purchase-request-budget-check-and-approval.json` | Budget check, snapshot, sequential Teams adaptive cards, first rejection ends the chain, requester notified |
| Power App | `app/` | Code App: request form with live budget panel and expected approval route; list of my requests with status, check and decisions |
| Demo scenarios | `scenarios.py` | `create owner\|director\|over-budget`, `status` |
| Medallion + model | `sql/silver|gold/procurement/*`, `framework/bi_factory/models.py` ("Procurement Budget") | Actual spend by cost center and fiscal year, budget vs actual measures |
| Report | `framework/bi_factory/report.py` → "Procurement - Budget vs Actual" | Cover, *Budget vs Actual* (KPIs, DAX message, cumulative spend vs pro-rata budget, consumption by cost center, cost center matrix) and *Requests & Vendors* (requests table, top vendors, spend by credit rating) |

## Budget rule

`available = budget − actual spend − committed`

- **Budget**: `sbi_budget` for the cost center and fiscal year.
- **Actual spend**: `[Actual Spend]` from the Power BI model, the same DAX in the app and in the flow, so both show the same number.
- **Committed**: other requests of the cost center in *Pending approval* or *Approved*.
- **Fiscal year**: current calendar year. AdventureWorks purchasing is replayed with `fiscal_year = order year + 12` (2014 → FY2026).

Approval route (limits in environment variables `sbi_ApprovalLimitOwner` 5,000 and `sbi_ApprovalLimitDirector` 50,000):
up to 5k the cost center owner; up to 50k plus the finance director; above that, or any over-budget request, plus the CFO.
The app only previews the route; the flow decides.

## Power App (`app/`)

React + Vite Code App, built with the Power Apps CLI (`@microsoft/power-apps-cli`).

- Data sources: Dataverse `sbi_purchaserequest`, `sbi_costcenter`, `sbi_budget`, `systemuser`; Power BI connector (`ExecuteDatasetQuery`).
- `src/lib/budget.ts`: budget position and route preview. `src/components/`: `RequestForm`, `BudgetPanel`, `MyRequests`.
- Requests are created through the generated Dataverse service with the cost center bound by `sbi_CostCenter@odata.bind`.
  *Submit* writes status *Submitted*, which triggers the flow; *Save draft* writes *Draft* and can be submitted later from the list.

```powershell
cd power-platform/purchase-requests/app
npm install
npx --no-install pa auth login
npm run build
npx --no-install pa app push
```

Environment requirements: *Power Apps code apps* enabled on the environment (admin center → Settings → Product → Features), and users
licensed for Power Apps Premium. On first run each user consents to the Power BI connection.

## Tested

| Request | Scenario | Result |
|---|---|---|
| PR-01000 | $3,200 CC-110, within budget | Owner approved → Approved, requester notified |
| PR-01001 | $18,500 CC-120, within budget | Owner + director approved → Approved |
| PR-01002 | $120,000 CC-130, over budget ($88,591 available) | Owner approved, director rejected → Rejected, CFO never asked |
| PR-01003 | $1,200 CC-110 from the app (draft → submit) | Snapshot matches the app panel ($4,741,022.29 available, $3,200 committed) → Approved |
| PR-01004 | $18,500 CC-120, within budget (2026-12-03) | Owner + director approved in Teams → Approved; card used in the portfolio |
