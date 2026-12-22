-- Silver retail.store: one row per Contoso store (status is blank for open stores in the source)
-- key: store_id
SELECT
    CAST(StoreKey AS BIGINT)                              AS store_id,
    CAST(StoreCode AS STRING)                             AS store_code,
    NULLIF(TRIM(Description), '')                         AS store_name,
    CAST(GeoAreaKey AS BIGINT)                            AS geo_area_id,
    NULLIF(TRIM(CountryCode), '')                         AS country_code,
    NULLIF(TRIM(CountryName), '')                         AS country_name,
    NULLIF(TRIM(State), '')                               AS state_name,
    CAST(OpenDate AS DATE)                                AS open_date,
    CAST(CloseDate AS DATE)                               AS close_date,
    CAST(SquareMeters AS INT)                             AS square_meters_quantity,
    COALESCE(NULLIF(TRIM(Status), ''), 'Open')            AS store_status_name,
    CloseDate IS NULL                                     AS is_open
FROM lh_bronze.contoso.store
