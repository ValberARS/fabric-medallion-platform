-- Gold procurement.fact_budget: grain = one cost center and fiscal year. Additive: budget_amount (USD).
-- key: budget_id
SELECT
    b.budget_id,
    COALESCE(cc.cost_center_key, -1)                      AS cost_center_key,
    b.fiscal_year,
    b.budget_amount
FROM lh_silver.procurement.budget b
LEFT JOIN lh_gold.procurement.dim_cost_center cc ON cc.cost_center_id = b.cost_center_id
