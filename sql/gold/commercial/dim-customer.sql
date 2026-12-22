-- Gold commercial.dim_customer: one row per customer account (SCD 1); name from the person, or the store for resellers
-- key: customer_key
SELECT
    ABS(XXHASH64('customer', c.customer_id))              AS customer_key,
    c.customer_id,
    c.customer_code,
    COALESCE(s.store_name, p.full_name, 'Unknown')        AS customer_name,
    c.customer_type_name,
    s.store_name,
    p.first_name,
    p.last_name
FROM lh_silver.commercial.customer c
LEFT JOIN lh_silver.shared.person p ON p.person_id = c.person_id
LEFT JOIN lh_silver.commercial.store s ON s.store_id = c.store_id
UNION ALL
SELECT -1, NULL, NULL, 'Unknown', 'Unknown', NULL, NULL, NULL
