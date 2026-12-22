-- Gold commercial.dim_sales_person: one row per sales representative (SCD 1)
-- -1 = unknown, -2 = not applicable (online orders have no sales person)
-- key: sales_person_key
SELECT
    ABS(XXHASH64('sales_person', sp.sales_person_id))     AS sales_person_key,
    sp.sales_person_id,
    COALESCE(p.full_name, 'Unknown')                      AS sales_person_name,
    COALESCE(t.territory_name, 'No territory')            AS home_territory_name,
    sp.sales_quota_amount,
    sp.commission_pct
FROM lh_silver.commercial.sales_person sp
LEFT JOIN lh_silver.shared.person p ON p.person_id = sp.sales_person_id
LEFT JOIN lh_silver.commercial.sales_territory t ON t.territory_id = sp.territory_id
UNION ALL SELECT -1, NULL, 'Unknown', 'Unknown', NULL, NULL
UNION ALL SELECT -2, NULL, 'Online (no sales person)', 'Not applicable', NULL, NULL
