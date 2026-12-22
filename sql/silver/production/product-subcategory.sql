-- Silver production.product_subcategory: one row per product subcategory
-- key: product_subcategory_id
SELECT
    CAST(ProductSubcategoryID AS BIGINT)                  AS product_subcategory_id,
    CAST(ProductCategoryID AS BIGINT)                     AS product_category_id,
    NULLIF(TRIM(Name), '')                                AS product_subcategory_name,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.product_subcategory
