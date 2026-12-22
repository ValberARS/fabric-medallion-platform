-- Silver shared.state_province: one row per state or province
-- key: state_province_id
SELECT
    CAST(StateProvinceID AS BIGINT)                       AS state_province_id,
    NULLIF(TRIM(StateProvinceCode), '')                   AS state_province_code,
    NULLIF(TRIM(Name), '')                                AS state_province_name,
    NULLIF(TRIM(CountryRegionCode), '')                   AS country_region_code,
    CAST(TerritoryID AS BIGINT)                           AS territory_id,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.state_province
