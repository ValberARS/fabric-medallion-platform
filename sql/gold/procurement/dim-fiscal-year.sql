-- Gold procurement.dim_fiscal_year: one row per fiscal year that has a budget, a purchase order or a purchase request.
-- Purchase orders use the demo replay (order year + 12, see fact_purchase_order_line). is_current_year follows today's date.
-- key: fiscal_year
WITH years AS (
    SELECT fiscal_year FROM lh_silver.procurement.budget
    UNION SELECT YEAR(order_date) + 12 FROM lh_silver.procurement.purchase_order
    UNION SELECT COALESCE(fiscal_year, YEAR(requested_date)) FROM lh_silver.procurement.purchase_request
)
SELECT
    fiscal_year,
    CONCAT('FY', fiscal_year)                             AS fiscal_year_label,
    fiscal_year = YEAR(CURRENT_DATE())                    AS is_current_year
FROM years
WHERE fiscal_year IS NOT NULL
