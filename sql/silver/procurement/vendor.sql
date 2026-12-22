-- Silver procurement.vendor: one row per vendor (AdventureWorks Purchasing.Vendor)
-- key: vendor_id
SELECT
    CAST(BusinessEntityID AS BIGINT)                      AS vendor_id,
    NULLIF(TRIM(AccountNumber), '')                       AS vendor_code,
    NULLIF(TRIM(Name), '')                                AS vendor_name,
    CAST(CreditRating AS INT)                             AS credit_rating_code,
    CASE CAST(CreditRating AS INT) WHEN 1 THEN 'Superior' WHEN 2 THEN 'Excellent' WHEN 3 THEN 'Above average'
         WHEN 4 THEN 'Average' WHEN 5 THEN 'Below average' END AS credit_rating_name,
    CAST(PreferredVendorStatus AS BOOLEAN)                AS is_preferred,
    CAST(ActiveFlag AS BOOLEAN)                           AS is_active,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.vendor
