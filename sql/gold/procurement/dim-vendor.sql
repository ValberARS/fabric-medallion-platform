-- Gold procurement.dim_vendor: one row per vendor (SCD 1)
-- key: vendor_key
SELECT
    ABS(XXHASH64('vendor', vendor_id))                    AS vendor_key,
    vendor_id,
    vendor_code,
    vendor_name,
    credit_rating_name,
    is_preferred,
    is_active
FROM lh_silver.procurement.vendor
UNION ALL
SELECT -1, NULL, NULL, 'Unknown', 'Unknown', NULL, NULL
