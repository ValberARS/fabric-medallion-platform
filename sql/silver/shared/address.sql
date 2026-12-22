-- Silver shared.address: one row per address, city-level fields and coordinates only (street lines stay in Bronze: data minimization).
-- SpatialLocation arrives as WKT text "POINT (longitude latitude)"; POINT (0 0) is a placeholder in the source, not a place: NULL here.
-- key: address_id
SELECT
    CAST(AddressID AS BIGINT)                             AS address_id,
    NULLIF(TRIM(City), '')                                AS city_name,
    NULLIF(TRIM(PostalCode), '')                          AS postal_code,
    CAST(StateProvinceID AS BIGINT)                       AS state_province_id,
    CASE WHEN SpatialLocation = 'POINT (0 0)' THEN NULL
         ELSE CAST(REGEXP_EXTRACT(SpatialLocation, 'POINT \\(([-0-9.]+) ([-0-9.]+)\\)', 2) AS DOUBLE) END AS latitude,
    CASE WHEN SpatialLocation = 'POINT (0 0)' THEN NULL
         ELSE CAST(REGEXP_EXTRACT(SpatialLocation, 'POINT \\(([-0-9.]+) ([-0-9.]+)\\)', 1) AS DOUBLE) END AS longitude,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.address
