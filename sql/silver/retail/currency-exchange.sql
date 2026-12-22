-- Silver retail.currency_exchange: one daily rate per currency pair (float in the source, fixed decimal here)
-- key: rate_date, from_currency_code, to_currency_code
SELECT
    CAST(Date AS DATE)                                    AS rate_date,
    NULLIF(TRIM(FromCurrency), '')                        AS from_currency_code,
    NULLIF(TRIM(ToCurrency), '')                          AS to_currency_code,
    CAST(Exchange AS DECIMAL(18,8))                       AS exchange_rate
FROM lh_bronze.contoso.currency_exchange
