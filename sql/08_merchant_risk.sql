-- Highest-loss merchants, ranked inside their category (top 2 of each).
WITH merchant_loss AS (
    SELECT category, merchant,
        COUNT(*)                                                AS transactions,
        SUM(is_fraud)                                           AS fraud_transactions,
        ROUND(100.0 * AVG(is_fraud), 2)                         AS fraud_rate_pct,
        ROUND(SUM(amt * is_fraud), 0)                           AS fraud_loss
    FROM transactions
    GROUP BY category, merchant
    HAVING COUNT(*) >= 500
)
SELECT *,
    RANK() OVER (PARTITION BY category ORDER BY fraud_loss DESC) AS rank_in_category
FROM merchant_loss
QUALIFY rank_in_category <= 2
ORDER BY fraud_loss DESC;
