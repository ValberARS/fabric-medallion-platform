-- Gold commercial.dim_sales_territory: one row per sales territory with its group and country (SCD 1)
-- key: territory_key
SELECT
    ABS(XXHASH64('sales_territory', t.territory_id))      AS territory_key,
    t.territory_id,
    t.territory_name,
    t.territory_group_name,
    t.country_region_code,
    COALESCE(c.country_region_name, 'Unknown')            AS country_region_name
FROM lh_silver.commercial.sales_territory t
LEFT JOIN lh_silver.shared.country_region c ON c.country_region_code = t.country_region_code
UNION ALL
SELECT -1, NULL, 'Unknown', 'Unknown', NULL, 'Unknown'
