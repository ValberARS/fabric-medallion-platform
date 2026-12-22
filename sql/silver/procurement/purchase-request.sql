-- Silver procurement.purchase_request: one row per purchase request (Dataverse sbi_purchaserequest, via Link to Fabric shortcut)
-- Choice values are decoded with the labels defined in power-platform/purchase-requests/dataverse.py (prefix 61234).
-- key: purchase_request_id
SELECT
    CAST(sbi_purchaserequestid AS STRING)                 AS purchase_request_id,
    NULLIF(TRIM(sbi_requestnumber), '')                   AS request_number,
    NULLIF(TRIM(sbi_name), '')                            AS request_title,
    CAST(sbi_costcenter AS STRING)                        AS cost_center_id,
    CAST(sbi_amount AS DECIMAL(19,4))                     AS request_amount,
    NULLIF(TRIM(sbi_vendor), '')                          AS vendor_name,
    CAST(sbi_fiscalyear AS INT)                           AS fiscal_year,
    CASE CAST(sbi_status AS INT) WHEN 612340001 THEN 'Draft' WHEN 612340002 THEN 'Submitted' WHEN 612340003 THEN 'Pending approval'
         WHEN 612340004 THEN 'Approved' WHEN 612340005 THEN 'Rejected' WHEN 612340006 THEN 'Cancelled' END AS request_status_name,
    CASE CAST(sbi_approvallevel AS INT) WHEN 612340001 THEN 'Cost center owner' WHEN 612340002 THEN 'Finance director'
         WHEN 612340003 THEN 'CFO' END                    AS approval_level_name,
    CASE CAST(sbi_budgetcheck AS INT) WHEN 612340001 THEN 'Within budget' WHEN 612340002 THEN 'Over budget' END AS budget_check_name,
    CAST(sbi_availableamount AS DECIMAL(19,4))            AS available_at_submission_amount,
    CAST(createdon AS DATE)                               AS requested_date,
    CAST(sbi_decidedon AS TIMESTAMP)                      AS decided_ts,
    NULLIF(TRIM(createdbyname), '')                       AS requested_by_name,
    CAST(modifiedon AS TIMESTAMP)                         AS source_modified_ts
FROM lh_bronze.dataverse.sbi_purchaserequest
WHERE COALESCE(IsDelete, FALSE) = FALSE
