-- Silver production.product_category: one row per product category
-- key: product_category_id
SELECT
    CAST(ProductCategoryID AS BIGINT)                     AS product_category_id,
    NULLIF(TRIM(Name), '')                                AS product_category_name,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.product_category
