# Gold quality

- Reconciled with the source SQL Server: 7/7 checks
- Fact foreign keys without orphans or nulls: 14/14
- Dimensions with unknown member and unique surrogate keys: 10/10

## Reconciliation (source SQL Server vs Gold)

| check | source | gold | difference |
| --- | --- | --- | --- |
| commercial: order lines | 121,317.0000 | 121,317.0000 | 0.0 |
| commercial: net sales (sum LineTotal at 4 decimals) | 109,846,381.4250 | 109,846,381.4250 | 0.0 |
| commercial: quantity | 274,914.0000 | 274,914.0000 | 0.0 |
| commercial: net sales 2013 | 43,622,479.0675 | 43,622,479.0675 | 0.0 |
| retail: order lines | 2,098,633.0000 | 2,098,633.0000 | 0.0 |
| retail: net sales USD (sum Quantity x NetPrice) | 2,127,928,914.5655 | 2,127,928,914.5655 | 0.0 |
| retail: cost USD | 938,996,196.6653 | 938,996,196.6653 | 0.0 |

## Fact foreign keys

| foreign key | rows | orphans | unknown (-1) % | not applicable (-2) % |
| --- | --- | --- | --- | --- |
| commercial.fact_sales.order_date_key -> shared.dim_date.date_key | 121,317 | 0 | 0.0 | 0.0 |
| commercial.fact_sales.due_date_key -> shared.dim_date.date_key | 121,317 | 0 | 0.0 | 0.0 |
| commercial.fact_sales.ship_date_key -> shared.dim_date.date_key | 121,317 | 0 | 0.0 | 0.0 |
| commercial.fact_sales.customer_key -> commercial.dim_customer.customer_key | 121,317 | 0 | 0.0 | 0.0 |
| commercial.fact_sales.product_key -> commercial.dim_product.product_key | 121,317 | 0 | 0.0 | 0.0 |
| commercial.fact_sales.sales_person_key -> commercial.dim_sales_person.sales_person_key | 121,317 | 0 | 0.0 | 49.785 |
| commercial.fact_sales.territory_key -> commercial.dim_sales_territory.territory_key | 121,317 | 0 | 0.0 | 0.0 |
| commercial.fact_sales.promotion_key -> commercial.dim_promotion.promotion_key | 121,317 | 0 | 0.0 | 0.0 |
| commercial.fact_sales.ship_to_geography_key -> commercial.dim_geography.geography_key | 121,317 | 0 | 0.0 | 0.0 |
| retail.fact_sales.order_date_key -> shared.dim_date.date_key | 2,098,633 | 0 | 0.0 | 0.0 |
| retail.fact_sales.delivery_date_key -> shared.dim_date.date_key | 2,098,633 | 0 | 0.0 | 0.0 |
| retail.fact_sales.customer_key -> retail.dim_customer.customer_key | 2,098,633 | 0 | 0.0 | 0.0 |
| retail.fact_sales.product_key -> retail.dim_product.product_key | 2,098,633 | 0 | 0.0 | 0.0 |
| retail.fact_sales.store_key -> retail.dim_store.store_key | 2,098,633 | 0 | 0.0 | 0.0 |

## Dimensions

| dimension | rows | members | unknown/n.a. rows | unique keys |
| --- | --- | --- | --- | --- |
| shared.dim_date | 6,210 | 6,210 | 0 | yes |
| commercial.dim_customer | 19,821 | 19,820 | 1 | yes |
| commercial.dim_product | 505 | 504 | 1 | yes |
| commercial.dim_sales_person | 19 | 17 | 2 | yes |
| commercial.dim_sales_territory | 11 | 10 | 1 | yes |
| commercial.dim_promotion | 17 | 16 | 1 | yes |
| commercial.dim_geography | 614 | 613 | 1 | yes |
| retail.dim_customer | 88,064 | 88,063 | 1 | yes |
| retail.dim_product | 2,518 | 2,517 | 1 | yes |
| retail.dim_store | 75 | 74 | 1 | yes |
