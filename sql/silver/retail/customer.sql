-- Silver retail.customer: one row per Contoso retail customer
-- key: customer_id
SELECT
    CAST(CustomerKey AS BIGINT)                           AS customer_id,
    CAST(GeoAreaKey AS BIGINT)                            AS geo_area_id,
    NULLIF(TRIM(Title), '')                               AS title_name,
    NULLIF(TRIM(GivenName), '')                           AS first_name,
    NULLIF(TRIM(MiddleInitial), '')                       AS middle_initial_code,
    NULLIF(TRIM(Surname), '')                             AS last_name,
    CONCAT_WS(' ', NULLIF(TRIM(GivenName), ''), NULLIF(TRIM(Surname), '')) AS full_name,
    NULLIF(TRIM(Gender), '')                              AS gender_name,
    CAST(Birthday AS DATE)                                AS birth_date,
    NULLIF(TRIM(Occupation), '')                          AS occupation_name,
    NULLIF(TRIM(Company), '')                             AS company_name,
    NULLIF(TRIM(City), '')                                AS city_name,
    NULLIF(TRIM(State), '')                               AS state_code,
    NULLIF(TRIM(StateFull), '')                           AS state_name,
    NULLIF(TRIM(ZipCode), '')                             AS postal_code,
    NULLIF(TRIM(Country), '')                             AS country_code,
    NULLIF(TRIM(CountryFull), '')                         AS country_name,
    NULLIF(TRIM(Continent), '')                           AS continent_name,
    CAST(Latitude AS DOUBLE)                              AS latitude,
    CAST(Longitude AS DOUBLE)                             AS longitude,
    CAST(StartDT AS DATE)                                 AS customer_start_date,
    CAST(EndDT AS DATE)                                   AS customer_end_date
FROM lh_bronze.contoso.customer
