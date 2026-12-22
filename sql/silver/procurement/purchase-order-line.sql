-- Silver procurement.purchase_order_line: one row per purchase order line (AdventureWorks Purchasing.PurchaseOrderDetail)
-- key: purchase_order_line_id
SELECT
    CAST(PurchaseOrderDetailID AS BIGINT)                 AS purchase_order_line_id,
    CAST(PurchaseOrderID AS BIGINT)                       AS purchase_order_id,
    CAST(ProductID AS BIGINT)                             AS product_id,
    CAST(DueDate AS DATE)                                 AS due_date,
    CAST(OrderQty AS INT)                                 AS order_quantity,
    CAST(UnitPrice AS DECIMAL(19,4))                      AS unit_price_amount,
    CAST(LineTotal AS DECIMAL(19,4))                      AS line_amount,
    CAST(ReceivedQty AS DECIMAL(9,2))                     AS received_quantity,
    CAST(RejectedQty AS DECIMAL(9,2))                     AS rejected_quantity,
    CAST(StockedQty AS DECIMAL(9,2))                      AS stocked_quantity,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.purchase_order_detail
