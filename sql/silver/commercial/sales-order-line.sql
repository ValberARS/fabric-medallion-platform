-- Silver commercial.sales_order_line: one row per sales order line (AdventureWorks Sales.SalesOrderDetail)
-- key: sales_order_line_id
SELECT
    CAST(SalesOrderDetailID AS BIGINT)                    AS sales_order_line_id,
    CAST(SalesOrderID AS BIGINT)                          AS sales_order_id,
    CAST(ProductID AS BIGINT)                             AS product_id,
    CAST(SpecialOfferID AS BIGINT)                        AS special_offer_id,
    NULLIF(TRIM(CarrierTrackingNumber), '')               AS carrier_tracking_code,
    CAST(OrderQty AS INT)                                 AS order_quantity,
    CAST(UnitPrice AS DECIMAL(19,4))                      AS unit_price_amount,
    CAST(UnitPriceDiscount AS DECIMAL(9,6))               AS unit_price_discount_pct,
    CAST(LineTotal AS DECIMAL(19,4))                      AS line_amount,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.sales_order_detail
