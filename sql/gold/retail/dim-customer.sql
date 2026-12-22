-- Gold retail.dim_customer: one row per Contoso retail customer (SCD 1), with geography and an age band at load date
-- key: customer_key
SELECT
    ABS(XXHASH64('retail_customer', customer_id))         AS customer_key,
    customer_id,
    COALESCE(full_name, 'Unknown')                        AS customer_name,
    gender_name,
    birth_date,
    CASE WHEN birth_date IS NULL THEN 'Unknown'
         WHEN FLOOR(MONTHS_BETWEEN(CURRENT_DATE(), birth_date) / 12) < 25 THEN '18-24'
         WHEN FLOOR(MONTHS_BETWEEN(CURRENT_DATE(), birth_date) / 12) < 35 THEN '25-34'
         WHEN FLOOR(MONTHS_BETWEEN(CURRENT_DATE(), birth_date) / 12) < 45 THEN '35-44'
         WHEN FLOOR(MONTHS_BETWEEN(CURRENT_DATE(), birth_date) / 12) < 55 THEN '45-54'
         WHEN FLOOR(MONTHS_BETWEEN(CURRENT_DATE(), birth_date) / 12) < 65 THEN '55-64'
         ELSE '65+' END                                   AS age_band_name,
    occupation_name,
    city_name,
    state_name,
    country_name,
    continent_name
FROM lh_silver.retail.customer
UNION ALL
SELECT -1, NULL, 'Unknown', NULL, NULL, 'Unknown', NULL, NULL, NULL, 'Unknown', 'Unknown'
