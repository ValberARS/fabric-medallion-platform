-- Gold commercial.dim_promotion: one row per promotion (special offer), "No Discount" included as a real member (SCD 1)
-- key: promotion_key
SELECT
    ABS(XXHASH64('promotion', special_offer_id))          AS promotion_key,
    special_offer_id,
    special_offer_desc                                    AS promotion_name,
    offer_type_name                                       AS promotion_type_name,
    offer_category_name                                   AS promotion_category_name,
    discount_pct,
    start_date,
    end_date
FROM lh_silver.commercial.special_offer
UNION ALL
SELECT -1, NULL, 'Unknown', 'Unknown', 'Unknown', NULL, NULL, NULL
