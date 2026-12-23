-- One row per transaction with only what was known at that moment.
-- Every window ends 1 second BEFORE the current transaction, so nothing leaks from the future
-- and the transaction never counts itself. Past fraud labels are not used: in real life they
-- arrive days or weeks later, through disputes.
CREATE OR REPLACE TABLE features AS
SELECT
    trans_num, ts, card, is_fraud, amt, category,
    EXTRACT(hour FROM ts)                                       AS hour_of_day,
    EXTRACT(isodow FROM ts)                                     AS day_of_week,
    -- haversine distance between the cardholder's home and the merchant, in km
    2 * 6371 * ASIN(SQRT(
        POWER(SIN(RADIANS(merch_lat - lat) / 2), 2)
        + COS(RADIANS(lat)) * COS(RADIANS(merch_lat))
        * POWER(SIN(RADIANS(merch_lon - lon) / 2), 2)))         AS distance_km,
    COUNT(*) OVER past_1h                                       AS txns_past_1h,
    COUNT(*) OVER past_24h                                      AS txns_past_24h,
    COALESCE(SUM(amt) OVER past_24h, 0)                         AS spend_past_24h,
    amt / AVG(amt) OVER past_30d                                AS amt_vs_card_avg_30d,
    amt / AVG(amt) OVER category_30d                            AS amt_vs_card_category_avg_30d
FROM transactions
WINDOW
    past_1h  AS (PARTITION BY card ORDER BY ts
                 RANGE BETWEEN INTERVAL 1 HOUR PRECEDING AND INTERVAL 1 SECOND PRECEDING),
    past_24h AS (PARTITION BY card ORDER BY ts
                 RANGE BETWEEN INTERVAL 24 HOUR PRECEDING AND INTERVAL 1 SECOND PRECEDING),
    past_30d AS (PARTITION BY card ORDER BY ts
                 RANGE BETWEEN INTERVAL 30 DAY PRECEDING AND INTERVAL 1 SECOND PRECEDING),
    category_30d AS (PARTITION BY card, category ORDER BY ts
                 RANGE BETWEEN INTERVAL 30 DAY PRECEDING AND INTERVAL 1 SECOND PRECEDING);
