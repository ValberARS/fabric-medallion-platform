# Architecture and design notes

Metadata-driven **ELT** into a **medallion architecture** (Bronze → Silver → Gold) on Microsoft Fabric, fed by an on-premises SQL Server through the on-premises data gateway.

## Architecture

```
SQL Server 2025 (local, "on-prem")            Microsoft Fabric: workspace Data-Practice
  AdventureWorks2022 (OLTP, 6 schemas)  ──┐
  ContosoV2 (1M orders, 5.3M rows)      ──┴─ gateway on-premises data gateway ──► lh_bronze  (<source>.<table>, faithful copy)
                                                                            lh_silver  (<domain>.<entity>, typed, clean)
                                                                            lh_gold    (<domain>.dim_/fact_, star schema)
                                          lh_framework: metadata.load_control (what to load, order, status)
```

| Item | Folder | Role |
| --- | --- | --- |
| `lh_framework` | Metadata-Driven ELT Framework | `metadata` = load control · `inspection` = source discovery |
| `lh_bronze` / `lh_silver` / `lh_gold` | Medallion | One lakehouse per layer, schemas enabled |
| `Loading/` pipelines + `Loading/Backend/` notebooks | Metadata-Driven ELT Framework | Generic loaders driven by `load_control` |

## Sources

| Connection | Database | Bronze schema |
| --- | --- | --- |
| `conn_adventureworks_dev` | AdventureWorks2022 | `adventureworks` |
| `conn_contoso_dev` | ContosoV2 | `contoso` |

The gateway reads with the SQL login `fabric_reader` (`db_datareader` only): the platform can never write to the source.

## Framework

| Item | Kind | Role |
| --- | --- | --- |
| `metadata.load_control` | Delta table (`lh_framework`) | One row per target table: source, connection, query, `load_sequence`, `load_weight`, `is_active` + last run status. Seeded from `framework/metadata/load_control.csv` (Git) by `sync_load_control`; rows leaving the seed are deactivated, never deleted |
| `metadata.load_run_log` | Delta table (`lh_framework`) | Append-only history of every load (batch, status, rows, timing, error): parallel loads never write the same row |
| `Loading/run_load_individual` | Pipeline (entry point) | `load_id` → notebook `load_individual` |
| `Loading/run_load_domains` | Pipeline (entry point) | `domains`, `layers`, `max_parallel`, `skip_succeeded_since` → notebook `load_domains` |
| `Backend/load_individual` | Notebook | One control row: runs the copy pipeline, counts the target, appends to the run log |
| `Backend/load_domains` | Notebook | One `runMultiple` wave of `load_individual` per `load_sequence` (heavier first); folds the run log into `load_control` after each wave; a failed wave stops later ones |
| `Backend/copy_sql_server_to_lakehouse` | Pipeline | Generic Copy: any gateway connection + database + query → any lakehouse table |
| `Backend/sync_load_control` | Notebook | Seed CSV → `metadata.load_control` (MERGE) |

## Silver

One versioned Spark SQL file per entity in `sql/silver/<domain>/<entity>.sql`; `land.py` turns each file into a `load_control` row (`load_method = spark_sql`, `load_sequence = 2`, weight = rows of the Bronze tables it reads, key from the `-- key:` header). The framework adds the technical columns (`dp_row_hash`, `dp_source_system`, `dp_batch_id`, `dp_inserted_ts`, `dp_updated_ts`, `is_deleted`) and fails the load if the declared key is duplicated or null.

| Domain | Entities | Source |
| --- | --- | --- |
| `commercial` | sales_order, sales_order_line, customer, store, sales_person, sales_territory, special_offer | AdventureWorks |
| `production` | product, product_subcategory, product_category | AdventureWorks |
| `shared` | person, state_province, country_region, currency | AdventureWorks |
| `retail` | sales_order_line, customer, product, store, currency_exchange | Contoso (a second business, kept in its own domain) |

Rules applied (harness `data-standards`): snake_case English names with standard suffixes (`_id`, `_code`, `_name`, `_date`, `_amount` DECIMAL(19,4), `_pct` fraction, `_rate` DECIMAL(18,8)), `TRIM` + empty string → NULL, business dates as DATE, source flags as `is_` booleans, coded values named (order status, product line, person type). Personal XML (demographics, contact info) stays in Bronze. Evidence: `framework/experiments/silver_quality/results.md` (row counts = Bronze, 17 foreign keys without orphans, types match suffixes).

## Gold

Kimball star schemas in `sql/gold/<domain>/`, loaded by the same framework: dimensions in wave 3, facts in wave 4 (facts look up dimension keys).

| Schema | Fact (grain) | Dimensions |
| --- | --- | --- |
| `commercial` | `fact_sales`: one AdventureWorks order line | `dim_customer`, `dim_product`, `dim_sales_person`, `dim_sales_territory`, `dim_promotion` + `shared.dim_date` (order, due, ship) |
| `retail` | `fact_sales`: one Contoso order line, USD + local currency | `dim_customer`, `dim_product`, `dim_store` + `shared.dim_date` (order, delivery) |
| `shared` | | `dim_date`: conformed daily calendar, `date_key` yyyymmdd, first order year to end of next year |

- Surrogate keys: `ABS(XXHASH64(entity, natural_id))` BIGINT, stable across full reloads and parallel loads; uniqueness checked on every load.
- Every dimension has an unknown member `-1`; `dim_sales_person` also has `-2` "Online (no sales person)"; fact foreign keys are never null.
- Additive measures only as `*_amount` / `*_quantity`; unit prices and rates stay non-additive. Header-level freight and tax are another grain and stay out of the line fact.
- Evidence (`framework/experiments/gold_quality/results.md`): 7/7 business numbers reconciled to the source SQL Server with zero difference (line counts, net sales, quantity, net sales 2013, Contoso USD net sales and cost), 13/13 fact foreign keys without orphans, 9/9 dimensions with unknown member and unique keys.

## Data products (semantic models + reports)

Built by code in `framework/bi_factory/` and deployed to the workspace folder `Data Products/`:

| Item | What |
| --- | --- |
| `Commercial Sales` (semantic model) | Direct Lake on OneLake over `lh_gold.commercial` + `shared.dim_date`; 7 tables, 21 measures (base, PY / YTD / Δ / Δ%, percentages) |
| `Retail Sales` (semantic model) | Direct Lake on OneLake over `lh_gold.retail` + `shared.dim_date`; 5 tables, 20 measures, incl. local-currency sales shown only for one currency |
| `Commercial Sales - Executive Overview`, `Retail Sales - Executive Overview` (reports) | PBIR, 1920x1080, native visuals only, in the Start BIAI sample standard (harness `samples/ibcs-closing-en`): cover with dynamic period and clickable page cards, header card with three-line title, tab navigation and a synced year slicer, multi-value KPI card, a dynamic DAX message per page (storytelling), actual vs previous year by month with the change coloured in the labels, variance bars coloured by impact, matrices with data bars. Colours from `.dp/client-identity.md` |

Previous-year measures are like for like: a partial current year (AdventureWorks ends in Jun 2014, Contoso in Apr 2024) is compared with the same months of the previous year only.

Pipeline: `models.py` (spec: business names, keys hidden, descriptions, formats, display folders) → `build.py` (TMDL) → `report.py` (PBIR + `.pbip`) → harness lint + Power BI Modeling MCP offline load → `deploy.py` (create/update, Direct Lake framing, gate: every measure evaluates and DAX = SQL on `lh_gold` for totals, by year and by territory/currency) → `check_visuals.py` (every visual's query returns data). Open the `.pbip` files in Power BI Desktop to edit locally.

## Fabric app

`apps/commercial-sales-app/`: **Commercial Sales Pulse**, a Fabric app (Fabric Apps, Rayfin SDK, data app template) over the
`Commercial Sales` semantic model through a delegated `fabric-semanticmodel` connector (`executeQuery` only). Four pages share
one selection (year, territory group, category, country) that cross-filters and cross-highlights like a report; it opens on 2013
so every comparison with the previous year is available. Light and dark themes.

| Page | Analytics |
|---|---|
| Overview | KPI cards, five dynamic insights written from the query results (fastest and slowest country, largest bridge effect, ABC concentration, positivation, mix shift), monthly actual vs previous year, territory and category bars, top 20 products |
| Geography | World map with one bubble per ship-to city (size = net sales, colour = country) that zooms to the selected country or region, clickable country bars, country scorecard |
| Customers | Positivation KPIs (active customers / customer base, new customers), monthly positivation with new vs returning customers, positivation by territory, sales person ranking with rank movement vs the previous year |
| Products | ABC (Pareto) curve with class summary, price-volume-mix bridge (exact, product by product), category mix vs previous year, subcategory mix shift in percentage points |

The geography comes from Silver `shared.address` (city level, no street lines) and Gold `commercial.dim_geography` (city grain,
WKT points parsed to latitude/longitude; placeholder `POINT (0 0)` becomes NULL).

Every query composes the model's measures (validated with `run-dax-query`; charts with `npm run validate:visual`), so the
app matches the report and the deploy gate. Decision record: `docs/adr/2026-11-30-fabric-app-commercial-sales.md`.

```powershell
cd apps/commercial-sales-app
npm install
npx rayfin up        # build and deploy to the workspace (Fabric SSO)
```

## Platform wireframe

`docs/wireframe/medallion-wireframe.html` (open it in a browser) reads the whole platform from what is versioned here: source
domains and tables, a searchable column dictionary, silver entities, gold star schemas, the semantic layer (each Gold column and
its business name, relationships, measures by folder), the bus matrix, `metadata.load_control`, the last quality runs, an
architecture diagram and lineage matrices. Regenerate after any change to the catalog, `sql/`, `models.py` or a quality run:

```powershell
python framework/wireframe.py
python framework/wireframe.py --artifact <folder>/medallion-platform-wireframe.html   # shareable copy: page + wireframe-data.json
```

## Consumer bindings

`framework/bi_factory/verify_bindings.py` reads what is deployed in Fabric (not the local files) and checks that every consumer
reads the right Gold layer: both semantic models are Direct Lake on OneLake over `lh_gold` of this workspace, every partition is a
Gold base table (not a `vw_` view) with all its source columns, model row counts equal Gold row counts, each report is bound to
its model, and the Fabric app connector targets the Commercial Sales model. Last run: 50/50
(`framework/experiments/consumer_bindings/result.json`); a query through the app connector matched SQL on Gold year by year.

Naming follows the Data Practice standard: Bronze, Silver and Gold are engineering layers (snake_case English, `fact_`/`dim_`
prefixes); business names live in the semantic models, the single technical → business translation point (Direct Lake reads
Delta tables, not views). Keys stay hidden with their Gold name; every visible column and measure has a business name.

## Business views on Gold

For SQL users and agents that query the lh_gold SQL endpoint instead of a semantic model, the same mapping is published as
one view per Gold table, in the table's schema: `commercial.vw_fact_sales`, `shared.vw_dim_date`, … (12 views). Columns carry
the semantic model's business names (`[Net Amount]`, `[Category]`, `[Year]`); keys keep their Gold name so joins stay obvious.
The DDL is generated from `framework/bi_factory/models.py` into `sql/gold-views/` (edit the model spec, not the files) and
checked against the tables (rows and columns: 12/12, `framework/experiments/business_views/result.json`).

```powershell
python framework/business_views.py        # write DDL, CREATE OR ALTER VIEW, verify
```

```sql
SELECT p.[Category], SUM(s.[Net Amount]) AS [Net Sales]
FROM commercial.vw_fact_sales s
JOIN shared.vw_dim_date d ON d.date_key = s.order_date_key
JOIN commercial.vw_dim_product p ON p.product_key = s.product_key
WHERE d.[Year] = 2013
GROUP BY p.[Category];   -- total 43,622,479.07 = Net Sales in the semantic model
```

## Notes

Source types Copy cannot carry (`hierarchyid`, `geography`, `xml`, `uniqueidentifier`) are cast to text in the generated source query. Technical tables (`dbo`) and `Person.Password` (credential hashes) are catalogued but inactive.

## Run

```powershell
az login --tenant <tenant> --allow-no-subscriptions
python framework/provision.py                     # folders, lakehouses, notebooks, pipelines (idempotent)
python framework/land.py                          # source catalog + load_control seed → lh_framework Files
python framework/run.py notebook sync_load_control
python framework/run.py pipeline run_load_domains layers=bronze max_parallel=8
python framework/sql.py framework "SELECT * FROM metadata.load_run_log"
```

Configuration lives in `.env` (gitignored). Test evidence: `framework/experiments/<name>/` (`run.py` or `verify.py` + `result.json` / `results.md`).
