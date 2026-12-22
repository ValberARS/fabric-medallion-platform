-- Silver commercial.sales_territory: one row per sales territory (YTD totals left out: derived, recomputed in Gold)
-- key: territory_id
SELECT
    CAST(TerritoryID AS BIGINT)                           AS territory_id,
    NULLIF(TRIM(Name), '')                                AS territory_name,
    NULLIF(TRIM(`Group`), '')                             AS territory_group_name,
    NULLIF(TRIM(CountryRegionCode), '')                   AS country_region_code,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.sales_territory
