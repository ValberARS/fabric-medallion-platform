-- Gold retail.dim_product: one row per Contoso retail product (SCD 1)
-- key: product_key
SELECT
    ABS(XXHASH64('retail_product', product_id))           AS product_key,
    product_id,
    product_code,
    product_name,
    product_category_name,
    product_subcategory_name,
    brand_name,
    manufacturer_name,
    color_name,
    unit_cost_amount,
    unit_price_amount
FROM lh_silver.retail.product
UNION ALL
SELECT -1, NULL, NULL, 'Unknown', 'Unknown', 'Unknown', 'Unknown', 'Unknown', NULL, NULL, NULL
