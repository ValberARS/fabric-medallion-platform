-- Gold retail.fact_sales: grain = one order line of the Contoso retail business
-- Prices are in USD (reporting currency); exchange_rate converts USD to the order currency (currency_code), kept for local amounts.
-- Additive: sold_quantity and every *_amount. Non-additive: unit prices and exchange_rate.
-- key: sales_order_line_id
SELECT
    l.sales_order_line_id,
    l.sales_order_id,
    l.line_number,
    COALESCE(CAST(DATE_FORMAT(l.order_date, 'yyyyMMdd') AS INT), -1)    AS order_date_key,
    COALESCE(CAST(DATE_FORMAT(l.delivery_date, 'yyyyMMdd') AS INT), -1) AS delivery_date_key,
    COALESCE(c.customer_key, -1)                          AS customer_key,
    COALESCE(p.product_key, -1)                           AS product_key,
    COALESCE(s.store_key, -1)                             AS store_key,
    l.currency_code,
    l.exchange_rate,
    l.sold_quantity,
    l.unit_price_amount,
    l.net_price_amount,
    CAST(l.unit_price_amount * l.sold_quantity AS DECIMAL(19,4))                         AS gross_amount,
    CAST((l.unit_price_amount - l.net_price_amount) * l.sold_quantity AS DECIMAL(19,4))  AS discount_amount,
    CAST(l.net_price_amount * l.sold_quantity AS DECIMAL(19,4))                          AS net_amount,
    CAST(l.unit_cost_amount * l.sold_quantity AS DECIMAL(19,4))                          AS cost_amount,
    CAST((l.net_price_amount - l.unit_cost_amount) * l.sold_quantity AS DECIMAL(19,4))   AS margin_amount,
    CAST(l.net_price_amount * l.sold_quantity * l.exchange_rate AS DECIMAL(19,4))        AS net_local_amount
FROM lh_silver.retail.sales_order_line l
LEFT JOIN lh_gold.retail.dim_customer c ON c.customer_id = l.customer_id
LEFT JOIN lh_gold.retail.dim_product p ON p.product_id = l.product_id
LEFT JOIN lh_gold.retail.dim_store s ON s.store_id = l.store_id
