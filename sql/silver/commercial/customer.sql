-- Silver commercial.customer: one row per customer account; an individual (person) or a reseller (store)
-- key: customer_id
SELECT
    CAST(CustomerID AS BIGINT)                            AS customer_id,
    NULLIF(TRIM(AccountNumber), '')                       AS customer_code,
    CAST(PersonID AS BIGINT)                              AS person_id,
    CAST(StoreID AS BIGINT)                               AS store_id,
    CAST(TerritoryID AS BIGINT)                           AS territory_id,
    CASE WHEN StoreID IS NOT NULL THEN 'Reseller' ELSE 'Individual' END AS customer_type_name,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.customer
