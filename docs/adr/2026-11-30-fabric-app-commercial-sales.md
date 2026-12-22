# ADR 2026-11-30: Fabric app "Commercial Sales Pulse" over the Commercial Sales semantic model

## Context

The portfolio already has the report `Commercial Sales - Executive Overview`. The request was a Fabric app for one of the
commercial reports, to show the same data in a custom web front end hosted by Fabric.

## Report or app? (harness skill `fabric-data-apps`, five questions)

| Question | Answer |
| --- | --- |
| 1. Does the user only analyse, or change state? | Only analyses (read-only) |
| 2. Occasional write-back from the report context? | No |
| 3. Is data born in the process? | No |
| 4. Does the experience need its own navigation, state and product lifecycle? | Yes: a custom, branded web experience is the point of the portfolio piece |
| 5. Who maintains it? Team with TypeScript, tests and CI? | The portfolio owner, with the template's build, lint and visual validation |

Read-only, so no translytical task flow and no app-owned data.

## Decision

**Fabric Apps, architecture B (semantic model reader)**, created from the official data app template
(`npm create @microsoft/rayfin@2.0.1 -- --template dataapp`), connector `salesmodel` of type `fabric-semanticmodel`
on `Commercial Sales`, operation `executeQuery` only, `auth: delegated`.

- Status checked on Microsoft Learn on 2026-11-30: [What are Fabric Apps?](https://learn.microsoft.com/fabric/apps/overview)
  (no preview marker; licensing via Fabric capacity or Power BI Pro) and
  [Create an app connected to a semantic model](https://learn.microsoft.com/fabric/apps/data-apps-template).
- Prerequisites: Fabric Apps tenant setting, Semantic Model Execute Queries REST API tenant setting, Build + Read on the
  model, workspace on a Fabric (trial) capacity.
- Every value comes from the model's measures (`Net Sales`, `Net Sales Δ% PY`, `Orders`, `Average Order Value`,
  `% Margin`, `% Online Sales`, `Quantity`), so the app matches the report and the DAX = SQL deploy gate.
  The only query-local logic: the change to PY is shown only when one year is selected (`HASONEVALUE`).
- Visuals interact like a report page through one `InteractionManager`: the year slicer, the territory and category
  bars are sources; KPIs, trend and the top-products grid are targets; bars cross-highlight.

## Security gates

| Gate | Status |
| --- | --- |
| Parameterised queries | No user text is concatenated into DAX: selections are compiled by the Interaction Manager into filter arguments and inserted at a fixed marker |
| Server-side validation | Not applicable (no writes) |
| Who can run | Fabric item permission "Run and interact": every member of the workspace by default; share explicitly for others |
| Entity authorisation (`@role`) | Not applicable: data service disabled (`services.data.enabled: false`), no entities |
| Audit | Not applicable (no writes) |
| Environment | Deployed to the portfolio workspace `Data-Practice` (DEV/portfolio, no production data) |
| Secrets | None in code or bundle: Fabric SSO, delegated connector; `rayfin/.env*` git-ignored |
| Least privilege | Connector limited to `executeQuery`; RLS of the model would apply per user (none defined: sample data) |

## Cost (CU meters, no numbers invented)

From [Fabric Apps pricing](https://learn.microsoft.com/fabric/apps/pricing): OneLake reads to serve the static front end and
writes at deploy (background); each DAX query runs on the semantic model (interactive, Power BI / Direct Lake).
No SQL database, GraphQL or functions are used by this app.

## Consequences

- Plan B in a GA technology: the existing PBIR report (same model and measures).
- The capacity is a Fabric trial ending around mid-December 2026: before it ends, move the workspace to the paused F2
  `datapractice` or the app stops serving.
