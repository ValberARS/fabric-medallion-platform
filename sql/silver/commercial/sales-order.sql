-- Silver commercial.sales_order: one row per sales order (AdventureWorks Sales.SalesOrderHeader)
-- key: sales_order_id
SELECT
    CAST(SalesOrderID AS BIGINT)                          AS sales_order_id,
    NULLIF(TRIM(SalesOrderNumber), '')                    AS sales_order_code,
    CAST(RevisionNumber AS INT)                           AS revision_number,
    CAST(OrderDate AS DATE)                               AS order_date,
    CAST(DueDate AS DATE)                                 AS due_date,
    CAST(ShipDate AS DATE)                                AS ship_date,
    CAST(Status AS INT)                                   AS order_status_code,
    CASE Status WHEN 1 THEN 'In process' WHEN 2 THEN 'Approved' WHEN 3 THEN 'Backordered'
                WHEN 4 THEN 'Rejected' WHEN 5 THEN 'Shipped' WHEN 6 THEN 'Cancelled' END AS order_status_name,
    CAST(OnlineOrderFlag AS BOOLEAN)                      AS is_online_order,
    NULLIF(TRIM(PurchaseOrderNumber), '')                 AS purchase_order_code,
    CAST(CustomerID AS BIGINT)                            AS customer_id,
    CAST(SalesPersonID AS BIGINT)                         AS sales_person_id,
    CAST(TerritoryID AS BIGINT)                           AS territory_id,
    CAST(BillToAddressID AS BIGINT)                       AS bill_to_address_id,
    CAST(ShipToAddressID AS BIGINT)                       AS ship_to_address_id,
    CAST(ShipMethodID AS BIGINT)                          AS ship_method_id,
    CAST(CurrencyRateID AS BIGINT)                        AS currency_rate_id,
    CAST(SubTotal AS DECIMAL(19,4))                       AS subtotal_amount,
    CAST(TaxAmt AS DECIMAL(19,4))                         AS tax_amount,
    CAST(Freight AS DECIMAL(19,4))                        AS freight_amount,
    CAST(TotalDue AS DECIMAL(19,4))                       AS total_due_amount,
    NULLIF(TRIM(Comment), '')                             AS comment_desc,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.sales_order_header
