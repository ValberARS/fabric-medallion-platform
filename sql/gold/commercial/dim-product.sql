-- Gold commercial.dim_product: one row per product (SCD 1), category hierarchy flattened (snowflake stays in Silver)
-- key: product_key
SELECT
    ABS(XXHASH64('product', p.product_id))                AS product_key,
    p.product_id,
    p.product_code,
    p.product_name,
    COALESCE(c.product_category_name, 'No category')      AS product_category_name,
    COALESCE(s.product_subcategory_name, 'No subcategory') AS product_subcategory_name,
    COALESCE(p.product_line_name, 'No line')              AS product_line_name,
    p.class_name,
    p.style_name,
    p.color_name,
    p.size_code,
    p.standard_cost_amount,
    p.list_price_amount,
    p.is_finished_good,
    p.is_sellable,
    p.sell_start_date,
    p.sell_end_date
FROM lh_silver.production.product p
LEFT JOIN lh_silver.production.product_subcategory s ON s.product_subcategory_id = p.product_subcategory_id
LEFT JOIN lh_silver.production.product_category c ON c.product_category_id = s.product_category_id
UNION ALL
SELECT -1, NULL, NULL, 'Unknown', 'Unknown', 'Unknown', 'Unknown', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
