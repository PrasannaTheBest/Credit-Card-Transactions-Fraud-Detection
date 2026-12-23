-- When does fraud happen?
SELECT
    EXTRACT(hour FROM ts)                                       AS hour_of_day,
    COUNT(*)                                                    AS transactions,
    SUM(is_fraud)                                               AS fraud_transactions,
    ROUND(100.0 * AVG(is_fraud), 3)                             AS fraud_rate_pct,
    ROUND(100.0 * SUM(is_fraud) / SUM(SUM(is_fraud)) OVER (), 1) AS pct_of_all_fraud
FROM transactions
GROUP BY hour_of_day
ORDER BY hour_of_day;
