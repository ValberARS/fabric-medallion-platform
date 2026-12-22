-- Silver retail.sales_order_line: one row per order line of the Contoso retail business (Data.Sales; Orders/OrderRows
-- carry the same lines split in two and stay in Bronze). Composite natural key kept as parts and as "order|line" (data-types 2.5)
-- key: sales_order_line_id
SELECT
    CONCAT(CAST(OrderKey AS STRING), '|', CAST(LineNumber AS STRING)) AS sales_order_line_id,
    CAST(OrderKey AS BIGINT)                              AS sales_order_id,
    CAST(LineNumber AS INT)                               AS line_number,
    CAST(OrderDate AS DATE)                               AS order_date,
    CAST(DeliveryDate AS DATE)                            AS delivery_date,
    CAST(CustomerKey AS BIGINT)                           AS customer_id,
    CAST(StoreKey AS BIGINT)                              AS store_id,
    CAST(ProductKey AS BIGINT)                            AS product_id,
    CAST(Quantity AS INT)                                 AS sold_quantity,
    CAST(UnitPrice AS DECIMAL(19,4))                      AS unit_price_amount,
    CAST(NetPrice AS DECIMAL(19,4))                       AS net_price_amount,
    CAST(UnitCost AS DECIMAL(19,4))                       AS unit_cost_amount,
    NULLIF(TRIM(CurrencyCode), '')                        AS currency_code,
    CAST(ExchangeRate AS DECIMAL(18,8))                   AS exchange_rate
FROM lh_bronze.contoso.sales
