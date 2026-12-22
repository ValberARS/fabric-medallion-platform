"""Semantic model specs (English, business names) over the Gold star schemas. Built into TMDL by build.py.

Column tuple: (business name, gold column, data type, options) with options: key (hidden id), sort=<column>, fmt=<format>.
Relationship: (fact gold column, dimension table, dimension gold column, active).
"""
USD = '"$"#,0.00;-"$"#,0.00;"$"0.00'
USD0 = '"$"#,0;-"$"#,0;"$"0'
INT = "#,0"
PCT = "#,0.0%;-#,0.0%;#,0.0%"
DELTA_PCT = "+#,0.0%;-#,0.0%;#,0.0%"

DATE_TABLE = ("Date", "shared", "dim_date", "Calendar day (conformed across businesses). Marked as the date table: use it for every time analysis.", [
    ("date_key", "date_key", "int64", "key"),
    ("Date", "date", "dateTime", "fmt=yyyy-mm-dd"),
    ("Year", "year_number", "int64", "fmt=0"),
    ("Quarter", "quarter_name", "string", "sort=Quarter Number"),
    ("Quarter Number", "quarter_number", "int64", "hidden"),
    ("Year Quarter", "year_quarter_name", "string", ""),
    ("Month", "month_name", "string", "sort=Month Number"),
    ("Month Short", "month_short_name", "string", "sort=Month Number"),
    ("Month Number", "month_number", "int64", "hidden"),
    ("Year Month", "year_month_name", "string", "sort=Year Month Number"),
    ("Year Month Number", "year_month_number", "int64", "hidden"),
    ("ISO Week", "iso_week_number", "int64", "fmt=0"),
    ("Weekday", "day_of_week_name", "string", "sort=Weekday Number"),
    ("Weekday Number", "day_of_week_number", "int64", "hidden"),
    ("Is Business Day", "is_business_day", "boolean", ""),
])


def time_measures(base, fmt):
    return [
        # the last sale must be global: a table filter (Sales) would be evaluated in the outer context, i.e. per product/country
        (f"{base} PY", f"VAR LastKey = CALCULATE ( MAX ( Sales[order_date_key] ), REMOVEFILTERS () )\n"
         f"VAR LastSale = DATE ( INT ( LastKey / 10000 ), MOD ( INT ( LastKey / 100 ), 100 ), MOD ( LastKey, 100 ) )\nRETURN\n"
         f"    CALCULATE ( [{base}], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[Date] <= EDATE ( LastSale, -12 ) )", fmt, "02 Time",
         f"{base} in the same period of the previous year, like for like: previous-year dates stop one year before the last sale, "
         f"so a partial current year is compared with the same months only."),
        (f"{base} YTD", f"CALCULATE ( [{base}], DATESYTD ( 'Date'[Date] ) )", fmt, "02 Time",
         f"{base} accumulated from January 1 to the last date in context."),
        (f"{base} Δ PY", f"VAR CurrentValue = [{base}]\nVAR PreviousValue = [{base} PY]\nRETURN\n    IF ( NOT ISBLANK ( CurrentValue ) && NOT ISBLANK ( PreviousValue ), CurrentValue - PreviousValue )",
         fmt, "02 Time", f"Absolute change of {base} against the previous year. Blank when either year has no value."),
        (f"{base} Δ% PY", f"DIVIDE ( [{base} Δ PY], [{base} PY] )", DELTA_PCT, "02 Time",
         f"Percent change of {base} against the previous year. Blank when the previous year has no value."),
    ]


TEXT = "@"  # text measures (UX), as in the harness samples
UX = "zz UX"


def ux_measures(message_overview, message_detail, detail_page):
    """Presentation measures used by the report (colours, labels, period, dynamic messages)."""
    color = lambda base: (f"UX Color {base} Δ PY", f"VAR Delta = [{base} Δ PY]\nRETURN\n    SWITCH ( TRUE (), ISBLANK ( Delta ), \"#605E5C\", "
                          f"Delta >= 0, \"#2E7D32\", \"#C62828\" )", TEXT, UX,
                          f"UX: colour of the {base} variance to PY (green growth, red decline, grey without PY). Used in labels, bars and cards.")
    label = lambda base: (f"UX Label {base} Δ% PY", f"VAR Delta = [{base} Δ% PY]\nRETURN\n    IF ( NOT ISBLANK ( Delta ), IF ( Delta >= 0, \"▲ \", \"▼ \" ) "
                          f"& FORMAT ( ABS ( Delta ), \"0.0%\", \"en-US\" ) )", TEXT, UX,
                          f"UX: {base} percent change to PY with an arrow (▲ 4.2% / ▼ 2.1%); blank without PY. Used in the KPI card and chart labels.")
    return [
        color("Net Sales"), color("Orders"), label("Net Sales"), label("Orders"),
        ("UX Period", "VAR FirstSale = CALCULATE ( MIN ( 'Date'[Date] ), Sales )\nVAR LastSale = CALCULATE ( MAX ( 'Date'[Date] ), Sales )\nRETURN\n"
         "    IF ( ISBLANK ( FirstSale ), \"No sales in the selection\", FORMAT ( FirstSale, \"mmm yyyy\", \"en-US\" ) & \" – \" "
         "& FORMAT ( LastSale, \"mmm yyyy\", \"en-US\" ) )", TEXT, UX,
         "UX: first and last month with sales in the selection (e.g. Jan 2013 – Dec 2013). Used on the cover and in page titles."),
        ("UX Message Overview", message_overview, TEXT, UX, "UX: dynamic headline of the Overview page (sales, change to PY, where sales come from)."),
        (f"UX Message {detail_page}", message_detail, TEXT, UX, f"UX: dynamic headline of the {detail_page} page."),
    ]


def top(table, column, among=None):  # DAX: the member of table[column] with the highest Net Sales in the current filter
    values = f"VALUES ( {table}[{column}] )" if not among else f"FILTER ( VALUES ( {table}[{column}] ), {among} )"
    return f"MAXX ( TOPN ( 1, {values}, [Net Sales] ), {table}[{column}] )"


def share(table, column, var):
    return f"FORMAT ( DIVIDE ( CALCULATE ( [Net Sales], {table}[{column}] = {var} ), [Net Sales] ), \"0%\", \"en-US\" )"


MONEY_M = "FORMAT ( [Net Sales] / 1e6, \"$#,0.0\", \"en-US\" ) & \"M\""
DELTA_TEXT = "IF ( NOT ISBLANK ( [Net Sales Δ% PY] ), \", \" & [UX Label Net Sales Δ% PY] & \" vs the same months last year\" )"

MODELS = {
    "Commercial Sales": {
        "folder": "Data Products/Commercial",
        "description": "AdventureWorks commercial sales (bikes and accessories, 2011-2014): order lines with customer, product, sales person, territory and promotion. Amounts in USD.",
        "tables": [
            ("Sales", "commercial", "fact_sales", "One row per sales order line. Measures live in this table, grouped by display folder.", [
                ("sales_order_line_id", "sales_order_line_id", "int64", "key"),
                ("Sales Order", "sales_order_code", "string", ""),
                ("order_date_key", "order_date_key", "int64", "key"), ("due_date_key", "due_date_key", "int64", "key"),
                ("ship_date_key", "ship_date_key", "int64", "key"), ("customer_key", "customer_key", "int64", "key"),
                ("product_key", "product_key", "int64", "key"), ("sales_person_key", "sales_person_key", "int64", "key"),
                ("territory_key", "territory_key", "int64", "key"), ("promotion_key", "promotion_key", "int64", "key"),
                ("ship_to_geography_key", "ship_to_geography_key", "int64", "key"),
                ("Is Online Order", "is_online_order", "boolean", ""),
                ("Order Status", "order_status_name", "string", ""),
                ("Order Quantity", "order_quantity", "int64", "hidden fmt=#,0"),
                ("Unit Price", "unit_price_amount", "decimal", f"hidden fmt={USD}"),
                ("Gross Amount", "gross_amount", "decimal", f"hidden fmt={USD}"),
                ("Discount Amount", "discount_amount", "decimal", f"hidden fmt={USD}"),
                ("Net Amount", "net_amount", "decimal", f"hidden fmt={USD}"),
                ("Cost Amount", "cost_amount", "decimal", f"hidden fmt={USD}"),
                ("Margin Amount", "margin_amount", "decimal", f"hidden fmt={USD}"),
            ]),
            ("Customer", "commercial", "dim_customer", "Customer account: an individual or a reseller store. -1 = unknown.", [
                ("customer_key", "customer_key", "int64", "key"), ("Customer Code", "customer_code", "string", ""),
                ("Customer", "customer_name", "string", ""), ("Customer Type", "customer_type_name", "string", ""),
                ("Store", "store_name", "string", ""),
            ]),
            ("Product", "commercial", "dim_product", "Product with its category hierarchy and price list. -1 = unknown.", [
                ("product_key", "product_key", "int64", "key"), ("Product Code", "product_code", "string", ""),
                ("Product", "product_name", "string", ""), ("Category", "product_category_name", "string", ""),
                ("Subcategory", "product_subcategory_name", "string", ""), ("Product Line", "product_line_name", "string", ""),
                ("Class", "class_name", "string", ""), ("Style", "style_name", "string", ""), ("Color", "color_name", "string", ""),
                ("Size", "size_code", "string", ""), ("List Price", "list_price_amount", "decimal", f"fmt={USD}"),
                ("Is Sellable", "is_sellable", "boolean", ""),
            ]),
            ("Sales Person", "commercial", "dim_sales_person", "Sales representative. -1 = unknown, -2 = online orders (no sales person).", [
                ("sales_person_key", "sales_person_key", "int64", "key"), ("Sales Person", "sales_person_name", "string", ""),
                ("Home Territory", "home_territory_name", "string", ""),
            ]),
            ("Territory", "commercial", "dim_sales_territory", "Sales territory of the order, with region group and country. -1 = unknown.", [
                ("territory_key", "territory_key", "int64", "key"), ("Territory", "territory_name", "string", ""),
                ("Territory Group", "territory_group_name", "string", ""), ("Country", "country_region_name", "string", ""),
            ]),
            ("Geography", "commercial", "dim_geography", "Ship-to city of the order, with state, country and coordinates (average of the city's valid addresses; blank when the source only had placeholder coordinates). -1 = unknown.", [
                ("geography_key", "geography_key", "int64", "key"), ("City", "city_name", "string", "cat=City"),
                ("State", "state_province_name", "string", "cat=StateOrProvince"), ("Country", "country_region_name", "string", "cat=Country"),
                ("Country Code", "country_region_code", "string", ""), ("Latitude", "latitude", "double", "cat=Latitude"),
                ("Longitude", "longitude", "double", "cat=Longitude"),
            ]),
            ("Promotion", "commercial", "dim_promotion", "Promotion applied to the order line ('No Discount' is a real member). -1 = unknown.", [
                ("promotion_key", "promotion_key", "int64", "key"), ("Promotion", "promotion_name", "string", ""),
                ("Promotion Type", "promotion_type_name", "string", ""), ("Promotion Category", "promotion_category_name", "string", ""),
                ("Discount %", "discount_pct", "decimal", f"fmt={PCT}"),
            ]),
            DATE_TABLE,
        ],
        "relationships": [
            ("Sales", "order_date_key", "Date", "date_key", True), ("Sales", "due_date_key", "Date", "date_key", False),
            ("Sales", "ship_date_key", "Date", "date_key", False), ("Sales", "customer_key", "Customer", "customer_key", True),
            ("Sales", "product_key", "Product", "product_key", True), ("Sales", "sales_person_key", "Sales Person", "sales_person_key", True),
            ("Sales", "territory_key", "Territory", "territory_key", True), ("Sales", "promotion_key", "Promotion", "promotion_key", True),
            ("Sales", "ship_to_geography_key", "Geography", "geography_key", True),
        ],
        "measures": [
            ("Net Sales", "SUM ( Sales[Net Amount] )", USD0, "01 Base", "Sales after line discounts, in USD (sum of order line totals). Default measure for sales or revenue questions. Freight and tax are excluded."),
            ("Gross Sales", "SUM ( Sales[Gross Amount] )", USD0, "01 Base", "Unit price times quantity before discounts, in USD."),
            ("Discount", "SUM ( Sales[Discount Amount] )", USD0, "01 Base", "Value of promotion discounts given on order lines, in USD."),
            ("Cost", "SUM ( Sales[Cost Amount] )", USD0, "01 Base", "Quantity times the product's current standard cost, in USD."),
            ("Margin", "SUM ( Sales[Margin Amount] )", USD0, "01 Base", "Net Sales minus Cost, in USD."),
            ("Quantity", "SUM ( Sales[Order Quantity] )", INT, "01 Base", "Units sold."),
            ("Orders", "DISTINCTCOUNT ( Sales[Sales Order] )", INT, "01 Base", "Number of distinct sales orders."),
            ("Order Lines", "COUNTROWS ( Sales )", INT, "01 Base", "Number of sales order lines."),
            ("Customers", "DISTINCTCOUNT ( Sales[customer_key] )", INT, "01 Base", "Number of distinct customers who ordered in the period."),
            ("Average Order Value", "DIVIDE ( [Net Sales], [Orders] )", USD, "01 Base", "Net Sales per order, in USD."),
            ("Customer Base", "VAR PeriodEnd = MAX ( 'Date'[Date] )\nRETURN\n    CALCULATE ( [Customers], REMOVEFILTERS ( 'Date' ), 'Date'[Date] <= PeriodEnd )",
             INT, "01 Base", "Distinct customers with at least one order up to the end of the period: the base that positivation is measured against. Other filters (territory, product...) apply."),
            ("New Customers", "VAR PeriodStart = MIN ( 'Date'[date_key] )\nRETURN\n    COUNTROWS (\n        FILTER (\n            VALUES ( Sales[customer_key] ),\n"
             "            CALCULATE ( MIN ( Sales[order_date_key] ), REMOVEFILTERS ( 'Date' ) ) >= PeriodStart\n        )\n    )",
             INT, "01 Base", "Customers whose first order ever (within the other filters) falls in the period."),
            *time_measures("Net Sales", USD0),
            *time_measures("Orders", INT),
            *time_measures("Quantity", INT),
            ("% Margin", "DIVIDE ( [Margin], [Net Sales] )", PCT, "04 Percentages", "Margin as a share of Net Sales."),
            ("% Discount", "DIVIDE ( [Discount], [Gross Sales] )", PCT, "04 Percentages", "Discount as a share of Gross Sales."),
            ("% Positivation", "DIVIDE ( [Customers], [Customer Base] )", PCT, "04 Percentages",
             "Positivation: share of the customer base (customers with any order up to the end of the period) that ordered in the period."),
            ("% Online Sales", "DIVIDE ( CALCULATE ( [Net Sales], Sales[Is Online Order] = TRUE () ), [Net Sales] )", PCT, "04 Percentages",
             "Share of Net Sales from online orders (orders with no sales person)."),
            *ux_measures(
                f"VAR TopGroup = {top('Territory', 'Territory Group')}\nVAR TopCategory = {top('Product', 'Category')}\nRETURN\n"
                f"    \"Net sales \" & {MONEY_M} & {DELTA_TEXT}\n"
                f"        & \". \" & TopGroup & \" brings \" & {share('Territory', 'Territory Group', 'TopGroup')} & \"; \"\n"
                f"        & TopCategory & \" make \" & {share('Product', 'Category', 'TopCategory')} & \" at a \"\n"
                f"        & FORMAT ( [% Margin], \"0.0%\", \"en-US\" ) & \" margin.\"",
                f"VAR TopSubcategory = {top('Product', 'Subcategory')}\nVAR TopProduct = {top('Product', 'Product')}\n"
                f"VAR TopRep = {top(chr(39) + 'Sales Person' + chr(39), 'Sales Person', chr(39) + 'Sales Person' + chr(39) + '[Sales Person] <> \"Online (no sales person)\"')}\nRETURN\n"
                f"    TopSubcategory & \" lead with \" & {share('Product', 'Subcategory', 'TopSubcategory')} & \" of net sales; best seller: \" & TopProduct\n"
                f"        & \". Online orders are \" & FORMAT ( [% Online Sales], \"0%\", \"en-US\" ) & \" of sales; top sales person: \" & TopRep & \".\"",
                "Products"),
        ],
    },
    "Retail Sales": {
        "folder": "Data Products/Retail",
        "description": "Contoso retail sales (2015-2024, 2.1M order lines): customers, products and stores in 5 currencies. Amounts in USD unless the measure says local currency.",
        "tables": [
            ("Sales", "retail", "fact_sales", "One row per retail order line. Measures live in this table, grouped by display folder.", [
                ("sales_order_line_id", "sales_order_line_id", "string", "key"),
                ("Order Number", "sales_order_id", "int64", "fmt=0"),
                ("Line Number", "line_number", "int64", "hidden"),
                ("order_date_key", "order_date_key", "int64", "key"), ("delivery_date_key", "delivery_date_key", "int64", "key"),
                ("customer_key", "customer_key", "int64", "key"), ("product_key", "product_key", "int64", "key"),
                ("store_key", "store_key", "int64", "key"),
                ("Currency", "currency_code", "string", ""),
                ("Exchange Rate", "exchange_rate", "decimal", "hidden"),
                ("Quantity Sold", "sold_quantity", "int64", "hidden fmt=#,0"),
                ("Unit Price", "unit_price_amount", "decimal", f"hidden fmt={USD}"),
                ("Net Price", "net_price_amount", "decimal", f"hidden fmt={USD}"),
                ("Gross Amount", "gross_amount", "decimal", f"hidden fmt={USD}"),
                ("Discount Amount", "discount_amount", "decimal", f"hidden fmt={USD}"),
                ("Net Amount", "net_amount", "decimal", f"hidden fmt={USD}"),
                ("Cost Amount", "cost_amount", "decimal", f"hidden fmt={USD}"),
                ("Margin Amount", "margin_amount", "decimal", f"hidden fmt={USD}"),
                ("Net Local Amount", "net_local_amount", "decimal", "hidden fmt=#,0.00"),
            ]),
            ("Customer", "retail", "dim_customer", "Retail customer with geography and age band. -1 = unknown.", [
                ("customer_key", "customer_key", "int64", "key"), ("Customer", "customer_name", "string", ""),
                ("Gender", "gender_name", "string", ""), ("Age Band", "age_band_name", "string", ""),
                ("Occupation", "occupation_name", "string", ""), ("City", "city_name", "string", ""),
                ("State", "state_name", "string", ""), ("Country", "country_name", "string", ""), ("Continent", "continent_name", "string", ""),
            ]),
            ("Product", "retail", "dim_product", "Retail product with brand and category. -1 = unknown.", [
                ("product_key", "product_key", "int64", "key"), ("Product Code", "product_code", "string", ""),
                ("Product", "product_name", "string", ""), ("Category", "product_category_name", "string", ""),
                ("Subcategory", "product_subcategory_name", "string", ""), ("Brand", "brand_name", "string", ""),
                ("Manufacturer", "manufacturer_name", "string", ""), ("Color", "color_name", "string", ""),
                ("List Price", "unit_price_amount", "decimal", f"fmt={USD}"),
            ]),
            ("Store", "retail", "dim_store", "Store (physical or online) with country and status. -1 = unknown.", [
                ("store_key", "store_key", "int64", "key"), ("Store Code", "store_code", "string", ""),
                ("Store", "store_name", "string", ""), ("Country", "country_name", "string", ""), ("State", "state_name", "string", ""),
                ("Store Status", "store_status_name", "string", ""), ("Square Meters", "square_meters_quantity", "int64", "fmt=#,0"),
            ]),
            DATE_TABLE,
        ],
        "relationships": [
            ("Sales", "order_date_key", "Date", "date_key", True), ("Sales", "delivery_date_key", "Date", "date_key", False),
            ("Sales", "customer_key", "Customer", "customer_key", True), ("Sales", "product_key", "Product", "product_key", True),
            ("Sales", "store_key", "Store", "store_key", True),
        ],
        "measures": [
            ("Net Sales", "SUM ( Sales[Net Amount] )", USD0, "01 Base", "Net price times quantity, in USD (reporting currency). Default measure for sales or revenue questions."),
            ("Gross Sales", "SUM ( Sales[Gross Amount] )", USD0, "01 Base", "List unit price times quantity before discounts, in USD."),
            ("Discount", "SUM ( Sales[Discount Amount] )", USD0, "01 Base", "Difference between list and net price times quantity, in USD."),
            ("Cost", "SUM ( Sales[Cost Amount] )", USD0, "01 Base", "Unit cost times quantity, in USD."),
            ("Margin", "SUM ( Sales[Margin Amount] )", USD0, "01 Base", "Net Sales minus Cost, in USD."),
            ("Quantity", "SUM ( Sales[Quantity Sold] )", INT, "01 Base", "Units sold."),
            ("Orders", "DISTINCTCOUNT ( Sales[Order Number] )", INT, "01 Base", "Number of distinct orders."),
            ("Customers", "DISTINCTCOUNT ( Sales[customer_key] )", INT, "01 Base", "Number of distinct customers who ordered in the period."),
            ("Average Order Value", "DIVIDE ( [Net Sales], [Orders] )", USD, "01 Base", "Net Sales per order, in USD."),
            ("Net Sales Local Currency", "IF ( HASONEVALUE ( Sales[Currency] ), SUM ( Sales[Net Local Amount] ) )", "#,0", "01 Base",
             "Net Sales in the order currency. Shown only when one currency is in context: amounts in different currencies are not added."),
            *time_measures("Net Sales", USD0),
            *time_measures("Orders", INT),
            ("% Margin", "DIVIDE ( [Margin], [Net Sales] )", PCT, "04 Percentages", "Margin as a share of Net Sales."),
            ("% Discount", "DIVIDE ( [Discount], [Gross Sales] )", PCT, "04 Percentages", "Discount as a share of Gross Sales."),
            *ux_measures(
                f"VAR TopContinent = {top('Customer', 'Continent')}\nVAR TopCategory = {top('Product', 'Category')}\nRETURN\n"
                f"    \"Net sales \" & {MONEY_M} & {DELTA_TEXT}\n"
                f"        & \". \" & TopContinent & \" brings \" & {share('Customer', 'Continent', 'TopContinent')} & \"; \"\n"
                f"        & TopCategory & \" lead with \" & {share('Product', 'Category', 'TopCategory')} & \" at a \"\n"
                f"        & FORMAT ( [% Margin], \"0.0%\", \"en-US\" ) & \" margin.\"",
                f"VAR TopStore = {top('Store', 'Store')}\nVAR TopAge = {top('Customer', 'Age Band')}\nVAR TopBrand = {top('Product', 'Brand')}\nRETURN\n"
                f"    TopStore & \" is the top store with \" & {share('Store', 'Store', 'TopStore')} & \" of net sales. Customers aged \" & TopAge\n"
                f"        & \" buy the most and \" & TopBrand & \" is the leading brand (\" & {share('Product', 'Brand', 'TopBrand')} & \").\"",
                "Stores"),
        ],
    },
    "Procurement Budget": {
        "folder": "Data Products/Procurement",
        "description": "Budget vs actual by cost center: budgets and purchase requests from the Purchase Requests app (Dataverse, Link to Fabric) and "
                       "AdventureWorks purchase orders as actual spend (fiscal year = order year + 12, demo replay). Amounts in USD.",
        "measures_table": "Purchase Orders",
        "tables": [
            ("Purchase Orders", "procurement", "fact_purchase_order_line", "One row per purchase order line: the actual spend. Measures live in this table.", [
                ("purchase_order_line_id", "purchase_order_line_id", "int64", "key"), ("Purchase Order", "purchase_order_id", "int64", "fmt=0"),
                ("vendor_key", "vendor_key", "int64", "key"), ("cost_center_key", "cost_center_key", "int64", "key"),
                ("fiscal_year", "fiscal_year", "int64", "key"), ("Spend Category", "spend_category", "string", ""),
                ("Order Date", "order_date", "dateTime", "fmt=yyyy-mm-dd"), ("Fiscal Month", "fiscal_month", "int64", "fmt=0"),
                ("Order Status", "order_status_name", "string", ""), ("Order Quantity", "order_quantity", "int64", "hidden fmt=#,0"),
                ("Line Amount", "line_amount", "decimal", f"hidden fmt={USD}"),
            ]),
            ("Budget", "procurement", "fact_budget", "One row per cost center and fiscal year: the approved budget.", [
                ("budget_id", "budget_id", "string", "key"), ("cost_center_key", "cost_center_key", "int64", "key"),
                ("fiscal_year", "fiscal_year", "int64", "key"), ("Budget Amount", "budget_amount", "decimal", f"hidden fmt={USD}"),
            ]),
            ("Purchase Requests", "procurement", "fact_purchase_request", "One row per purchase request from the app. Pending and approved requests are committed spend.", [
                ("purchase_request_id", "purchase_request_id", "string", "key"), ("Request Number", "request_number", "string", ""),
                ("Request", "request_title", "string", ""), ("cost_center_key", "cost_center_key", "int64", "key"),
                ("fiscal_year", "fiscal_year", "int64", "key"), ("Requested Date", "requested_date", "dateTime", "fmt=yyyy-mm-dd"),
                ("Decided On", "decided_ts", "dateTime", "fmt=yyyy-mm-dd"), ("Status", "request_status_name", "string", ""),
                ("Approval Level", "approval_level_name", "string", ""), ("Budget Check", "budget_check_name", "string", ""),
                ("Vendor", "vendor_name", "string", ""), ("Requested By", "requested_by_name", "string", ""),
                ("Request Amount", "request_amount", "decimal", f"hidden fmt={USD}"),
                ("Available at Submission", "available_at_submission_amount", "decimal", f"fmt={USD}"),
                ("Is Committed", "is_committed", "boolean", ""),
            ]),
            ("Cost Center", "procurement", "dim_cost_center", "Budget-holding unit; the spend category maps purchase orders to it. -1 = unknown.", [
                ("cost_center_key", "cost_center_key", "int64", "key"), ("Cost Center Code", "cost_center_code", "string", ""),
                ("Cost Center", "cost_center_name", "string", ""), ("Spend Category", "spend_category", "string", ""),
                ("Owner", "owner_email", "string", ""),
            ]),
            ("Vendor", "procurement", "dim_vendor", "Supplier of the purchase orders. -1 = unknown.", [
                ("vendor_key", "vendor_key", "int64", "key"), ("Vendor Code", "vendor_code", "string", ""), ("Vendor", "vendor_name", "string", ""),
                ("Credit Rating", "credit_rating_name", "string", ""), ("Is Preferred", "is_preferred", "boolean", ""),
            ]),
            ("Fiscal Year", "procurement", "dim_fiscal_year", "Fiscal year shared by budgets, purchase orders and requests.", [
                ("Fiscal Year", "fiscal_year", "int64", "fmt=0"), ("Fiscal Year Label", "fiscal_year_label", "string", ""),
                ("Is Current Year", "is_current_year", "boolean", ""),
            ]),
        ],
        "relationships": [
            ("Purchase Orders", "cost_center_key", "Cost Center", "cost_center_key", True), ("Purchase Orders", "vendor_key", "Vendor", "vendor_key", True),
            ("Purchase Orders", "fiscal_year", "Fiscal Year", "fiscal_year", True),
            ("Budget", "cost_center_key", "Cost Center", "cost_center_key", True), ("Budget", "fiscal_year", "Fiscal Year", "fiscal_year", True),
            ("Purchase Requests", "cost_center_key", "Cost Center", "cost_center_key", True),
            ("Purchase Requests", "fiscal_year", "Fiscal Year", "fiscal_year", True),
        ],
        "measures": [
            ("Budget", "SUM ( Budget[Budget Amount] )", USD0, "01 Budget", "Approved budget in USD for the cost centers and fiscal years in context."),
            ("Actual Spend", "SUM ( 'Purchase Orders'[Line Amount] )", USD0, "01 Budget",
             "Purchase order lines (excluding rejected orders), before tax and freight, in USD: the spend already incurred."),
            ("Committed", "CALCULATE ( SUM ( 'Purchase Requests'[Request Amount] ), 'Purchase Requests'[Is Committed] = TRUE () )", USD0, "01 Budget",
             "Purchase requests pending approval or approved, not yet purchase orders, in USD."),
            ("Available", "[Budget] - [Actual Spend] - [Committed]", USD0, "01 Budget",
             "Budget minus actual spend minus committed requests: what a new request can still use."),
            ("% Consumed", "DIVIDE ( [Actual Spend] + [Committed], [Budget] )", PCT, "01 Budget", "Actual spend plus committed as a share of the budget."),
            ("Actual Spend PY", "VAR CurrentYear = MAX ( 'Fiscal Year'[Fiscal Year] )\nRETURN\n"
             "    CALCULATE ( [Actual Spend], REMOVEFILTERS ( 'Fiscal Year' ), 'Fiscal Year'[Fiscal Year] = CurrentYear - 1 )", USD0, "01 Budget",
             "Actual spend of the previous fiscal year (full year)."),
            ("Orders Placed", "DISTINCTCOUNT ( 'Purchase Orders'[Purchase Order] )", INT, "02 Activity", "Number of purchase orders."),
            ("Requests", "COUNTROWS ( 'Purchase Requests' )", INT, "02 Activity", "Number of purchase requests."),
            ("Requested Amount", "SUM ( 'Purchase Requests'[Request Amount] )", USD0, "02 Activity", "Amount of the purchase requests, any status."),
            ("Approved Amount", "CALCULATE ( [Requested Amount], 'Purchase Requests'[Status] = \"Approved\" )", USD0, "02 Activity", "Amount of approved requests."),
            ("Pending Amount", "CALCULATE ( [Requested Amount], 'Purchase Requests'[Status] = \"Pending approval\" )", USD0, "02 Activity", "Amount waiting for approval."),
            ("Over Budget Requests", "CALCULATE ( [Requests], 'Purchase Requests'[Budget Check] = \"Over budget\" )", INT, "02 Activity",
             "Requests that exceeded the available budget when submitted (routed to the CFO)."),
            ("% Approved", "DIVIDE ( CALCULATE ( [Requests], 'Purchase Requests'[Status] = \"Approved\" ), "
             "CALCULATE ( [Requests], 'Purchase Requests'[Status] IN { \"Approved\", \"Rejected\" } ) )", PCT, "02 Activity",
             "Approved requests as a share of decided requests."),
            ("Actual Spend YTD", "VAR LastMonth = MAX ( 'Purchase Orders'[Fiscal Month] )\nRETURN\n"
             "    CALCULATE ( [Actual Spend], REMOVEFILTERS ( 'Purchase Orders'[Fiscal Month] ), 'Purchase Orders'[Fiscal Month] <= LastMonth )",
             USD0, "01 Budget", "Actual spend from the start of the fiscal year to the fiscal month in context."),
            ("Budget Pro Rata", "VAR LastMonth = MAX ( 'Purchase Orders'[Fiscal Month] )\nRETURN\n    DIVIDE ( [Budget] * LastMonth, 12 )", USD0, "01 Budget",
             "Budget spread evenly over twelve months, up to the fiscal month in context: the pace that would use the whole budget by year end."),
            ("UX Color Consumed", "VAR Consumed = [% Consumed]\nRETURN\n    SWITCH ( TRUE (), ISBLANK ( Consumed ), \"#605E5C\", Consumed > 1, \"#C62828\", "
             "Consumed >= 0.9, \"#B26A00\", \"#2E7D32\" )", TEXT, UX, "UX: colour of % Consumed (green below 90%, amber from 90%, red above 100%)."),
            ("UX Period", "VAR FiscalYear = MAX ( 'Fiscal Year'[Fiscal Year] )\nVAR LastMonth = CALCULATE ( MAX ( 'Purchase Orders'[Fiscal Month] ) )\nRETURN\n"
             "    \"FY\" & FiscalYear & IF ( NOT ISBLANK ( LastMonth ), \" · spend through \" & FORMAT ( DATE ( 2000, LastMonth, 1 ), \"MMMM\" ) )",
             TEXT, UX, "UX: fiscal year in context and the last month with purchase orders."),
            ("UX Message Budget",
             "VAR FiscalYear = MAX ( 'Fiscal Year'[Fiscal Year] )\n"
             "VAR Tightest = TOPN ( 1, FILTER ( VALUES ( 'Cost Center'[Cost Center] ), [Budget] > 0 ), [% Consumed], DESC )\n"
             "VAR TightestName = MAXX ( Tightest, 'Cost Center'[Cost Center] )\nVAR TightestConsumed = MAXX ( Tightest, [% Consumed] )\n"
             "VAR TightestAvailable = MAXX ( Tightest, [Available] )\nRETURN\n"
             "    IF ( ISBLANK ( [Budget] ), \"No budget for the selection.\",\n"
             "        \"FY\" & FiscalYear & \": \" & FORMAT ( [% Consumed], \"0.0%\" ) & \" of the \" & FORMAT ( [Budget], \"$#,0\" )\n"
             "            & \" budget is spent or committed, and \" & FORMAT ( [Available], \"$#,0\" ) & \" is still available. \" & TightestName\n"
             "            & \" is the tightest cost center: \" & FORMAT ( TightestConsumed, \"0.0%\" ) & \" used, \" & FORMAT ( TightestAvailable, \"$#,0\" ) & \" left.\" )",
             TEXT, UX, "UX: one-paragraph reading of the budget position for the selected fiscal year."),
            ("UX Message Requests",
             "VAR RequestCount = [Requests]\nVAR OverBudget = COALESCE ( [Over Budget Requests], 0 )\nRETURN\n"
             "    IF ( ISBLANK ( RequestCount ), \"No purchase requests in the selection.\",\n"
             "        RequestCount & IF ( RequestCount = 1, \" request for \", \" requests for \" ) & FORMAT ( [Requested Amount], \"$#,0\" ) & \": \"\n"
             "            & FORMAT ( COALESCE ( [Approved Amount], 0 ), \"$#,0\" ) & \" approved and \" & FORMAT ( COALESCE ( [Pending Amount], 0 ), \"$#,0\" ) & \" pending. \"\n"
             "            & SWITCH ( OverBudget, 0, \"None went over the available budget.\", 1, \"1 went over the available budget and was routed to the CFO.\",\n"
             "                OverBudget & \" went over the available budget and were routed to the CFO.\" ) )",
             TEXT, UX, "UX: one-paragraph reading of the purchase requests for the selected fiscal year."),
        ],
    },
}
