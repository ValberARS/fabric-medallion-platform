# Copilot Studio Agent That Answers From Your Power BI Model: Teams + Fabric

**Sales Insights** answers sales questions in Microsoft Teams with the same numbers as the Commercial Sales Power BI dashboard,
explains metric definitions and policies from the team's documents, and emails a summary when asked.

Most Copilot demos answer from documents only. This one answers numbers that match the dashboard, because every figure
comes from a DAX query on the governed semantic model (Fabric, Direct Lake on the Gold layer of this repo).

## How it works

```
Teams ─► Copilot Studio agent (generative orchestration, instructions: numbers only from tools)
           ├─ Get sales KPIs ──────► agent flow ─► Power BI "Run a query against a dataset" ─► Commercial Sales model (Fabric)
           ├─ Get sales breakdown ─► agent flow ─► same, ranked by one dimension with share and change to previous year
           ├─ Knowledge files ─────► metric glossary (generated from the model), dashboard FAQ, sample policy (uploaded, indexed in Dataverse)
           └─ Email sales summary ─► Office 365 Outlook, end-user credentials, asks the user to confirm before sending
```

| Piece | Where |
|---|---|
| DAX templates (the only queries the agent can run) | `dax/sales-kpis.dax`, `dax/sales-breakdown.dax` |
| Validation: DAX rendered as the flows do = SQL on Gold (13/13, incl. quote escaping) | `tools.py` → `validation/result.json` |
| Agent flows generated from the templates, deployed solution-aware | `flows.py` → `flows/*.json` |
| Agent as code (instructions, tools, knowledge, topics) | `agent/` (`pac copilot pull/push`) |
| Knowledge documents | `knowledge.py` → `knowledge/*.docx`, uploaded to the agent (`agent/knowledge/files/`) |

## Guardrails

- User text only reaches DAX inside string literals (quotes doubled, 100 characters); the breakdown dimension comes from a fixed map.
- Instructions forbid estimating: a tool error is reported as "unavailable", never answered from memory; web search is off.
- Previous year is like for like (same months), exactly as in the dashboard.
- Email uses the chatting user's mailbox and a strict confirmation step.
- Production note: the two query flows run with the author's Power BI connection (fine for a single-user demo). For many users,
  switch to per-user connections or a service principal so row-level security applies to each person.

## Test conversation (Copilot Studio test pane, 2026-11-30)

| Question | Answer | Check |
|---|---|---|
| How did net sales in 2013 compare with 2012? | $43.6M, +30.1% vs $33.5M | = dashboard |
| Which countries grew fastest in 2013? | Germany +366.3%, France +144.5%, United Kingdom +129.7%, Australia +99.1%, Canada +6.3%, United States +6.0% | = app scorecard |
| What is positivation and why is it 100% over all years? | 19,119 active of a 19,119 base | = model |
| Get the 2013 KPIs for Germany and email them to me | Builds the email with $2,565,221 net sales and asks to confirm | confirmation shown |
| Who has to approve a 10% discount on an order line? (2026-12-03) | The territory sales manager (5% to 15%), citing *Commercial Policy (sample)* | = policy document |

Knowledge: the three documents are uploaded to the agent as files (stored and indexed in Dataverse). They first lived in a SharePoint
library as a SharePoint knowledge source, which stopped working on 2026-12-02 (the tenant has no Microsoft 365 Copilot license, the likely reason): the
agent received the raw `.docx` content (base64 of the zip) instead of the text, while the source still showed *Ready*. Check the activity
map: retrieved snippets must be readable text. Two more SharePoint gotchas from the first version: in a tenant created in another language
the default library path is not `Shared Documents` (here `Documentos Compartilhados`), and a wrong path also shows *Ready* but returns nothing.
To refresh the documents, run `knowledge.py`, then replace the files on the agent's Knowledge page and `pac copilot pull`.

## Environment

Power Platform environment `Portfolio` (managed developer environment), solution `SalesInsightsAgent` (publisher prefix `sbi`):
agent `sbi_salesInsights`, 2 agent flows, connection references, 3 knowledge files. Teams channel enabled.
