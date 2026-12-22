-- Gold retail.dim_store: one row per Contoso store (SCD 1)
-- key: store_key
SELECT
    ABS(XXHASH64('retail_store', store_id))               AS store_key,
    store_id,
    store_code,
    store_name,
    country_name,
    state_name,
    store_status_name,
    is_open,
    open_date,
    close_date,
    square_meters_quantity
FROM lh_silver.retail.store
UNION ALL
SELECT -1, NULL, NULL, 'Unknown', 'Unknown', 'Unknown', 'Unknown', NULL, NULL, NULL, NULL
