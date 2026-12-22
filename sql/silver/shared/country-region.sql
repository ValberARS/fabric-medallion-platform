-- Silver shared.country_region: one row per country or region (ISO 3166 alpha-2)
-- key: country_region_code
SELECT
    NULLIF(TRIM(CountryRegionCode), '')                   AS country_region_code,
    NULLIF(TRIM(Name), '')                                AS country_region_name,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.country_region
