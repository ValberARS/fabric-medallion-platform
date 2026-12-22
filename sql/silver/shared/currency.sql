-- Silver shared.currency: one row per currency (ISO 4217)
-- key: currency_code
SELECT
    NULLIF(TRIM(CurrencyCode), '')                        AS currency_code,
    NULLIF(TRIM(Name), '')                                AS currency_name,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.currency
