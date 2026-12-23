-- Which transaction sizes carry the risk?
WITH banded AS (
    SELECT *,
        CASE WHEN amt < 10   THEN '1. under $10'
             WHEN amt < 50   THEN '2. $10-50'
             WHEN amt < 200  THEN '3. $50-200'
             WHEN amt < 500  THEN '4. $200-500'
             WHEN amt < 1000 THEN '5. $500-1,000'
             ELSE                 '6. $1,000 and over' END      AS amount_band
    FROM transactions
)
SELECT
    amount_band,
    COUNT(*)                                                    AS transactions,
    SUM(is_fraud)                                               AS fraud_transactions,
    ROUND(100.0 * AVG(is_fraud), 3)                             AS fraud_rate_pct
FROM banded
GROUP BY amount_band
ORDER BY amount_band;
