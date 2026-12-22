-- Gold commercial.dim_geography: one row per ship-to city (SCD 1), with the average of the valid coordinates of its addresses.
-- Natural key "country|state|city" (data-types 2.5). Cities whose addresses all had placeholder coordinates keep NULL lat/long
-- and are left off the map, never placed at 0,0. -1 = unknown.
-- key: geography_key
WITH city AS (
    SELECT
        cr.country_region_code,
        cr.country_region_name,
        sp.state_province_name,
        a.city_name,
        AVG(a.latitude)  AS latitude,
        AVG(a.longitude) AS longitude
    FROM lh_silver.shared.address a
    JOIN lh_silver.shared.state_province sp ON sp.state_province_id = a.state_province_id
    JOIN lh_silver.shared.country_region cr ON cr.country_region_code = sp.country_region_code
    GROUP BY cr.country_region_code, cr.country_region_name, sp.state_province_name, a.city_name
)
SELECT
    ABS(XXHASH64('geography', CONCAT_WS('|', country_region_code, state_province_name, city_name))) AS geography_key,
    CONCAT_WS('|', country_region_code, state_province_name, city_name) AS geography_id,
    city_name,
    state_province_name,
    country_region_name,
    country_region_code,
    CAST(latitude AS DOUBLE)  AS latitude,
    CAST(longitude AS DOUBLE) AS longitude
FROM city
UNION ALL
SELECT -1, NULL, 'Unknown', 'Unknown', 'Unknown', NULL, NULL, NULL
