-- Gold procurement.dim_cost_center: one row per cost center (SCD 1, mastered in Dataverse)
-- key: cost_center_key
SELECT
    ABS(XXHASH64('cost_center', cost_center_code))        AS cost_center_key,
    cost_center_id,
    cost_center_code,
    cost_center_name,
    spend_category,
    owner_email
FROM lh_silver.procurement.cost_center
UNION ALL
SELECT -1, NULL, 'Unknown', 'Unknown', NULL, NULL
