-- Silver commercial.special_offer: one row per promotion
-- key: special_offer_id
SELECT
    CAST(SpecialOfferID AS BIGINT)                        AS special_offer_id,
    NULLIF(TRIM(Description), '')                         AS special_offer_desc,
    CAST(DiscountPct AS DECIMAL(9,6))                     AS discount_pct,
    NULLIF(TRIM(Type), '')                                AS offer_type_name,
    NULLIF(TRIM(Category), '')                            AS offer_category_name,
    CAST(StartDate AS DATE)                               AS start_date,
    CAST(EndDate AS DATE)                                 AS end_date,
    CAST(MinQty AS INT)                                   AS min_quantity,
    CAST(MaxQty AS INT)                                   AS max_quantity,
    CAST(ModifiedDate AS TIMESTAMP)                       AS source_modified_ts
FROM lh_bronze.adventureworks.special_offer
