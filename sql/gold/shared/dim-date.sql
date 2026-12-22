-- Gold shared.dim_date: conformed daily calendar for both businesses, from Jan 1 of the first order year to Dec 31 of next year
-- date_key = yyyymmdd; -1 = unknown date. Business day = Monday to Friday (no holiday calendar in the sources)
-- The unknown member sits on the day before the first date (never NULL): the date column stays unique, non-blank and
-- contiguous, which the semantic model needs to mark it as a date table. Facts use it only when a date is missing.
-- key: date_key
WITH bounds AS (
    SELECT MAKE_DATE(YEAR(MIN(order_date)), 1, 1) AS first_date,
           MAKE_DATE(YEAR(CURRENT_DATE()) + 1, 12, 31) AS last_date
    FROM (SELECT order_date FROM lh_silver.commercial.sales_order
          UNION ALL SELECT order_date FROM lh_silver.retail.sales_order_line)
),
days AS (
    SELECT EXPLODE(SEQUENCE(first_date, last_date, INTERVAL 1 DAY)) AS date FROM bounds
)
SELECT
    CAST(DATE_FORMAT(date, 'yyyyMMdd') AS INT)            AS date_key,
    date,
    YEAR(date)                                            AS year_number,
    QUARTER(date)                                         AS quarter_number,
    CONCAT('Q', QUARTER(date))                            AS quarter_name,
    CONCAT(YEAR(date), '-Q', QUARTER(date))               AS year_quarter_name,
    MONTH(date)                                           AS month_number,
    DATE_FORMAT(date, 'MMMM')                             AS month_name,
    DATE_FORMAT(date, 'MMM')                              AS month_short_name,
    DATE_FORMAT(date, 'yyyy-MM')                          AS year_month_name,
    YEAR(date) * 100 + MONTH(date)                        AS year_month_number,
    WEEKOFYEAR(date)                                      AS iso_week_number,
    WEEKDAY(date) + 1                                     AS day_of_week_number,
    DATE_FORMAT(date, 'EEEE')                             AS day_of_week_name,
    DAY(date)                                             AS day_of_month_number,
    WEEKDAY(date) >= 5                                    AS is_weekend,
    WEEKDAY(date) < 5                                     AS is_business_day
FROM days
UNION ALL
SELECT -1, DATE_SUB(first_date, 1), NULL, NULL, 'Unknown', 'Unknown', NULL, 'Unknown', 'Unknown', 'Unknown', NULL, NULL, NULL, 'Unknown', NULL, NULL, NULL
FROM bounds
