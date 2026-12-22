# Fabric medallion platform: one governed number, from SQL Server to Teams

A Microsoft Fabric lakehouse loaded by a metadata-driven framework, with the Power BI models, Fabric App, Power Apps form, approval flow and Copilot Studio agent that read from it. Every layer is reconciled to the source, and every consumer returns the same number.

**See it in pictures:** [valberars.github.io](https://valberars.github.io/)

![Architecture: SQL Server and Dataverse into a Fabric medallion lakehouse, semantic models and five consumers](docs/images/architecture.png)

## What is inside

| Part | Folder | What it shows |
| --- | --- | --- |
| Metadata-driven ELT | `framework/`, `framework/metadata/` | One control table drives every load in waves. A new source table is a new row, not a new pipeline |
| Silver and Gold | `sql/` | One versioned Spark SQL file per entity, Kimball star schemas with stable hashed keys and unknown members |
| Semantic models and reports | `framework/bi_factory/` | Direct Lake models (TMDL) and reports (PBIR) generated from one Python spec, with a deploy gate that compares DAX to SQL |
| Fabric App | `apps/commercial-sales-app/` | React app where every chart is a DAX query over the semantic model |
| Purchase requests | `power-platform/purchase-requests/` | Power Apps code app with a live budget panel and a tiered Teams approval flow, generated as code |
| Sales agent | `power-platform/sales-insights-agent/` | Copilot Studio agent that runs curated DAX instead of estimating |
| Test evidence | `framework/experiments/` | Saved results of the reconciliation, quality and binding checks |

## Results on the test environment

| Check | Result |
| --- | --- |
| Bronze tables equal to the source, rows and columns | 75/75 |
| Gold business totals reconciled to SQL Server, zero difference | 7/7 |
| Deploy gates where DAX equals SQL | 12/12 |
| Binding checks across models, reports, apps and flows | 74/74 |
| DAX templates of the agent checked against SQL | 13/13 |

## Screens

| Power BI | Fabric App |
| --- | --- |
| ![Sales overview report](docs/images/04-02.webp) | ![Sales by city on a map](docs/images/03-03.webp) |

| Power Apps with live budget | Copilot Studio agent |
| --- | --- |
| ![New purchase request with budget panel](docs/images/05-02.webp) | ![Agent answering net sales questions](docs/images/07-02.webp) |

## Data and identifiers

The data comes from the Microsoft sample databases AdventureWorks and Contoso. No client data is used. Workspace, item, connection and environment IDs were replaced by placeholders such as `00000000-0000-0000-0000-000000000001`, so the projects need your own IDs before they can be deployed.

## Running it

You need a Microsoft Fabric capacity, an on-premises data gateway, SQL Server with the two sample databases, Python and Node.js 22.

1. Copy `.env.example` to `.env` and fill in your values. The file is ignored by Git.
2. Replace the placeholder IDs in `power-platform/**/flows.py`, `power-platform/sales-insights-agent/tools.py`, `apps/commercial-sales-app/rayfin/rayfin.yml`, `apps/commercial-sales-app/src/App.tsx` and `power-platform/purchase-requests/app/`.
3. Follow the run steps in [docs/architecture.md](docs/architecture.md), which also explains the design decisions, layers and tests.

`docs/wireframe/medallion-wireframe.html` is a self-contained page with the source catalogue, column dictionary, star schemas, semantic layer and lineage. Download it and open it in a browser.

## Third-party material

`apps/commercial-sales-app/` started from the Microsoft Fabric Apps data app template and keeps its [MIT license](apps/commercial-sales-app/LICENSE). The Power BI base theme files also come from Microsoft.

## Author

Valber Subtil, Data Architect and Senior Power BI Architect. [Portfolio](https://valberars.github.io/)
