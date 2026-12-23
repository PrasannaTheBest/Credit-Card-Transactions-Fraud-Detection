-- Where is fraud concentrated? Share of loss shows which categories matter most in dollars.
SELECT
    category,
    COUNT(*)                                                    AS transactions,
    SUM(is_fraud)                                               AS fraud_transactions,
    ROUND(100.0 * AVG(is_fraud), 3)                             AS fraud_rate_pct,
    ROUND(SUM(amt * is_fraud), 0)                               AS fraud_loss,
    ROUND(100.0 * SUM(amt * is_fraud) / SUM(SUM(amt * is_fraud)) OVER (), 1) AS pct_of_fraud_loss
FROM transactions
GROUP BY category
ORDER BY fraud_loss DESC;
