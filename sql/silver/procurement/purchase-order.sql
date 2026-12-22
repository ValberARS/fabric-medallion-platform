-- Silver procurement.purchase_order: one row per purchase order header (AdventureWorks Purchasing.PurchaseOrderHeader)
-- key: purchase_order_id
SELECT
    CAST(PurchaseOrderID AS BIGINT)                       AS purchase_order_id,
    CAST(RevisionNumber AS INT)                           AS revision_number,
    CAST(Status AS INT)                                   AS order_status_code,
    CASE CAST(Status AS INT) WHEN 1 THEN 'Pending' WHEN 2 THEN 'Approved' WHEN 3 THEN 'Rejected' WHEN 4 THEN 'Complete' END AS order_status_name,
    CAST(EmployeeID AS BIGINT)                            AS employee_id,
    CAST(VendorID AS BIGINT)                              AS vendor_id,
    CAST(ShipMethodID AS BIGINT)                          AS ship_method_id,
    CAST(OrderDate AS DATE)                               AS order_date,
    CAST(ShipDate AS DATE)                                AS ship_date,
    CAST(SubTotal AS DECIMAL(19,4))                       AS subtotal_amount,
    CAST(TaxAmt AS DECIMAL(19,4))                         AS tax_amount,
    CAST(Freight AS DECIMAL(19,4))                        AS freight_amount,
    CAST(TotalDue AS DECIMAL(19,4))                       AS total_due_amount,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.purchase_order_header
