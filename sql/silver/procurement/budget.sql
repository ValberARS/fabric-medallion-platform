-- Silver procurement.budget: one row per cost center and fiscal year (Dataverse sbi_budget, via Link to Fabric shortcut in Bronze)
-- key: budget_id
SELECT
    CAST(sbi_budgetid AS STRING)                          AS budget_id,
    CAST(sbi_costcenter AS STRING)                        AS cost_center_id,
    CAST(sbi_fiscalyear AS INT)                           AS fiscal_year,
    CAST(sbi_amount AS DECIMAL(19,4))                     AS budget_amount,
    CAST(modifiedon AS TIMESTAMP)                         AS source_modified_ts
FROM lh_bronze.dataverse.sbi_budget
WHERE COALESCE(IsDelete, FALSE) = FALSE AND statecode = 0
