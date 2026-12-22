-- Silver procurement.cost_center: one row per cost center (Dataverse sbi_costcenter, via Link to Fabric shortcut in Bronze)
-- key: cost_center_id
SELECT
    CAST(sbi_costcenterid AS STRING)                      AS cost_center_id,
    NULLIF(TRIM(sbi_code), '')                            AS cost_center_code,
    NULLIF(TRIM(sbi_name), '')                            AS cost_center_name,
    NULLIF(TRIM(sbi_spendcategory), '')                   AS spend_category,
    LOWER(NULLIF(TRIM(sbi_owneremail), ''))               AS owner_email,
    CAST(modifiedon AS TIMESTAMP)                         AS source_modified_ts
FROM lh_bronze.dataverse.sbi_costcenter
WHERE COALESCE(IsDelete, FALSE) = FALSE AND statecode = 0
