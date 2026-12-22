-- Silver retail.product: one row per Contoso retail product (category and subcategory arrive denormalized)
-- key: product_id
SELECT
    CAST(ProductKey AS BIGINT)                            AS product_id,
    NULLIF(TRIM(ProductCode), '')                         AS product_code,
    NULLIF(TRIM(ProductName), '')                         AS product_name,
    NULLIF(TRIM(Manufacturer), '')                        AS manufacturer_name,
    NULLIF(TRIM(Brand), '')                               AS brand_name,
    NULLIF(TRIM(Color), '')                               AS color_name,
    CAST(Weight AS DECIMAL(18,4))                         AS weight_quantity,
    NULLIF(TRIM(WeightUnit), '')                          AS weight_unit_code,
    CAST(Cost AS DECIMAL(19,4))                           AS unit_cost_amount,
    CAST(Price AS DECIMAL(19,4))                          AS unit_price_amount,
    CAST(CategoryKey AS BIGINT)                           AS product_category_id,
    NULLIF(TRIM(CategoryName), '')                        AS product_category_name,
    CAST(SubCategoryKey AS BIGINT)                        AS product_subcategory_id,
    NULLIF(TRIM(SubCategoryName), '')                     AS product_subcategory_name
FROM lh_bronze.contoso.product
