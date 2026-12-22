-- Silver commercial.store: one row per reseller store (demographics XML left in Bronze: not used downstream)
-- key: store_id
SELECT
    CAST(BusinessEntityID AS BIGINT)                      AS store_id,
    NULLIF(TRIM(Name), '')                                AS store_name,
    CAST(SalesPersonID AS BIGINT)                         AS sales_person_id,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.store
