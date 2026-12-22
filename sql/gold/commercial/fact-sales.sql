-- Gold commercial.fact_sales: grain = one sales order line (AdventureWorks)
-- Additive: order_quantity, gross/discount/net/cost/margin amounts. Non-additive: unit_price_amount (recompute in DAX).
-- Header-level freight and tax are another grain and stay out of this fact. cost = current standard cost x quantity.
-- key: sales_order_line_id
SELECT
    l.sales_order_line_id,
    o.sales_order_code,
    COALESCE(CAST(DATE_FORMAT(o.order_date, 'yyyyMMdd') AS INT), -1) AS order_date_key,
    COALESCE(CAST(DATE_FORMAT(o.due_date, 'yyyyMMdd') AS INT), -1)   AS due_date_key,
    COALESCE(CAST(DATE_FORMAT(o.ship_date, 'yyyyMMdd') AS INT), -1)  AS ship_date_key,
    COALESCE(c.customer_key, -1)                          AS customer_key,
    COALESCE(p.product_key, -1)                           AS product_key,
    CASE WHEN o.sales_person_id IS NULL THEN -2 ELSE COALESCE(sp.sales_person_key, -1) END AS sales_person_key,
    COALESCE(t.territory_key, -1)                         AS territory_key,
    COALESCE(pr.promotion_key, -1)                        AS promotion_key,
    COALESCE(g.geography_key, -1)                         AS ship_to_geography_key,
    o.is_online_order,
    o.order_status_name,
    l.order_quantity,
    l.unit_price_amount,
    CAST(l.unit_price_amount * l.order_quantity AS DECIMAL(19,4))                            AS gross_amount,
    CAST(l.unit_price_amount * l.order_quantity * l.unit_price_discount_pct AS DECIMAL(19,4)) AS discount_amount,
    l.line_amount                                                                            AS net_amount,
    CAST(p.standard_cost_amount * l.order_quantity AS DECIMAL(19,4))                         AS cost_amount,
    CAST(l.line_amount - p.standard_cost_amount * l.order_quantity AS DECIMAL(19,4))         AS margin_amount
FROM lh_silver.commercial.sales_order_line l
JOIN lh_silver.commercial.sales_order o ON o.sales_order_id = l.sales_order_id
LEFT JOIN lh_gold.commercial.dim_customer c ON c.customer_id = o.customer_id
LEFT JOIN lh_gold.commercial.dim_product p ON p.product_id = l.product_id
LEFT JOIN lh_gold.commercial.dim_sales_person sp ON sp.sales_person_id = o.sales_person_id
LEFT JOIN lh_gold.commercial.dim_sales_territory t ON t.territory_id = o.territory_id
LEFT JOIN lh_gold.commercial.dim_promotion pr ON pr.special_offer_id = l.special_offer_id
LEFT JOIN lh_silver.shared.address a ON a.address_id = o.ship_to_address_id
LEFT JOIN lh_silver.shared.state_province s ON s.state_province_id = a.state_province_id
LEFT JOIN lh_gold.commercial.dim_geography g ON g.geography_id = CONCAT_WS('|', s.country_region_code, s.state_province_name, a.city_name)
