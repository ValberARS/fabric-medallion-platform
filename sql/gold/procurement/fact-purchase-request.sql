-- Gold procurement.fact_purchase_request: grain = one purchase request (Power App). Additive: request_amount (USD).
-- Committed spend = requests pending approval or approved and not yet turned into purchase orders.
-- key: purchase_request_id
SELECT
    r.purchase_request_id,
    r.request_number,
    r.request_title,
    COALESCE(cc.cost_center_key, -1)                      AS cost_center_key,
    COALESCE(r.fiscal_year, YEAR(r.requested_date))       AS fiscal_year,
    r.requested_date,
    r.decided_ts,
    r.request_status_name,
    r.approval_level_name,
    r.budget_check_name,
    r.vendor_name,
    r.requested_by_name,
    r.request_amount,
    r.available_at_submission_amount,
    r.request_status_name IN ('Pending approval', 'Approved') AS is_committed
FROM lh_silver.procurement.purchase_request r
LEFT JOIN lh_gold.procurement.dim_cost_center cc ON cc.cost_center_id = r.cost_center_id
