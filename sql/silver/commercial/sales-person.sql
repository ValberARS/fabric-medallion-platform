-- Silver commercial.sales_person: one row per sales representative (name lives in shared.person, same id)
-- key: sales_person_id
SELECT
    CAST(BusinessEntityID AS BIGINT)                      AS sales_person_id,
    CAST(TerritoryID AS BIGINT)                           AS territory_id,
    CAST(SalesQuota AS DECIMAL(19,4))                     AS sales_quota_amount,
    CAST(Bonus AS DECIMAL(19,4))                          AS bonus_amount,
    CAST(CommissionPct AS DECIMAL(9,6))                   AS commission_pct,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.sales_person
