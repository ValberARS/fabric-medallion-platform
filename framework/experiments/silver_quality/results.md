# Silver quality

- Row counts equal to Bronze: 20/20 entities
- Relationships without orphans: 19/19
- Columns whose suffix and type disagree (`_date` date, `_amount`/`_pct`/`_rate` decimal, `_ts` timestamp): 0
- Tables missing technical `dp_` columns: 0 of 20

## Referential integrity

| relationship | rows with key | orphans |
| --- | --- | --- |
| commercial.sales_order_line.sales_order_id -> commercial.sales_order.sales_order_id | 121,317 | 0 |
| commercial.sales_order_line.product_id -> production.product.product_id | 121,317 | 0 |
| commercial.sales_order_line.special_offer_id -> commercial.special_offer.special_offer_id | 121,317 | 0 |
| commercial.sales_order.customer_id -> commercial.customer.customer_id | 31,465 | 0 |
| commercial.sales_order.sales_person_id -> commercial.sales_person.sales_person_id | 3,806 | 0 |
| commercial.sales_order.territory_id -> commercial.sales_territory.territory_id | 31,465 | 0 |
| commercial.customer.person_id -> shared.person.person_id | 19,119 | 0 |
| commercial.customer.store_id -> commercial.store.store_id | 1,336 | 0 |
| commercial.customer.territory_id -> commercial.sales_territory.territory_id | 19,820 | 0 |
| commercial.sales_person.sales_person_id -> shared.person.person_id | 17 | 0 |
| commercial.sales_territory.country_region_code -> shared.country_region.country_region_code | 10 | 0 |
| production.product.product_subcategory_id -> production.product_subcategory.product_subcategory_id | 295 | 0 |
| production.product_subcategory.product_category_id -> production.product_category.product_category_id | 37 | 0 |
| shared.state_province.country_region_code -> shared.country_region.country_region_code | 181 | 0 |
| shared.address.state_province_id -> shared.state_province.state_province_id | 19,614 | 0 |
| commercial.sales_order.ship_to_address_id -> shared.address.address_id | 31,465 | 0 |
| retail.sales_order_line.customer_id -> retail.customer.customer_id | 2,098,633 | 0 |
| retail.sales_order_line.product_id -> retail.product.product_id | 2,098,633 | 0 |
| retail.sales_order_line.store_id -> retail.store.store_id | 2,098,633 | 0 |

## Row counts

| entity | status | bronze rows | silver rows |
| --- | --- | --- | --- |
| silver.commercial.customer | succeeded | 19,820 | 19,820 |
| silver.commercial.sales_order | succeeded | 31,465 | 31,465 |
| silver.commercial.sales_order_line | succeeded | 121,317 | 121,317 |
| silver.commercial.sales_person | succeeded | 17 | 17 |
| silver.commercial.sales_territory | succeeded | 10 | 10 |
| silver.commercial.special_offer | succeeded | 16 | 16 |
| silver.commercial.store | succeeded | 701 | 701 |
| silver.production.product | succeeded | 504 | 504 |
| silver.production.product_category | succeeded | 4 | 4 |
| silver.production.product_subcategory | succeeded | 37 | 37 |
| silver.retail.currency_exchange | succeeded | 91,325 | 91,325 |
| silver.retail.customer | succeeded | 88,063 | 88,063 |
| silver.retail.product | succeeded | 2,517 | 2,517 |
| silver.retail.sales_order_line | succeeded | 2,098,633 | 2,098,633 |
| silver.retail.store | succeeded | 74 | 74 |
| silver.shared.address | succeeded | 19,614 | 19,614 |
| silver.shared.country_region | succeeded | 238 | 238 |
| silver.shared.currency | succeeded | 105 | 105 |
| silver.shared.person | succeeded | 19,972 | 19,972 |
| silver.shared.state_province | succeeded | 181 | 181 |
