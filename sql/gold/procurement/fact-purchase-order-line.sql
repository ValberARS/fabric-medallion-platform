-- Gold procurement.fact_purchase_order_line: grain = one purchase order line (AdventureWorks), the actual spend of the budget.
-- Additive: order_quantity, line_amount (actual spend, USD, before tax and freight). Rejected purchase orders are excluded.
-- spend_category: product category of the line; products without a category are raw materials. It maps the line to the cost
-- center whose spend category matches (Dataverse sbi_costcenter.sbi_spendcategory, Gold dim_cost_center).
-- fiscal_year: demo replay of the 2011-2014 history as fiscal years 2023-2026 (order year + 12), so the purchase request app
-- (live in 2026) checks budgets against a realistic year to date. order_date keeps the original source date.
-- key: purchase_order_line_id
WITH line AS (
    SELECT
        l.*,
        o.vendor_id,
        o.order_date,
        o.order_status_name,
        p.product_key,
        CASE WHEN p.product_category_name IS NULL OR p.product_category_name IN ('Unknown', 'No category') THEN 'Raw materials'
             ELSE p.product_category_name END             AS spend_category
    FROM lh_silver.procurement.purchase_order_line l
    JOIN lh_silver.procurement.purchase_order o ON o.purchase_order_id = l.purchase_order_id
    LEFT JOIN lh_gold.commercial.dim_product p ON p.product_id = l.product_id
    WHERE o.order_status_code <> 3
)
SELECT
    s.purchase_order_line_id,
    s.purchase_order_id,
    COALESCE(v.vendor_key, -1)                            AS vendor_key,
    COALESCE(s.product_key, -1)                           AS product_key,
    COALESCE(cc.cost_center_key, -1)                      AS cost_center_key,
    s.spend_category,
    s.order_date,
    YEAR(s.order_date) + 12                               AS fiscal_year,
    MONTH(s.order_date)                                   AS fiscal_month,
    s.order_status_name,
    s.order_quantity,
    s.unit_price_amount,
    s.line_amount
FROM line s
LEFT JOIN lh_gold.procurement.dim_vendor v ON v.vendor_id = s.vendor_id
LEFT JOIN lh_gold.procurement.dim_cost_center cc ON cc.spend_category = s.spend_category
