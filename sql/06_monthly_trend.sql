-- Is fraud getting worse? LAG compares each month with the one before it.
WITH monthly AS (
    SELECT
        CAST(date_trunc('month', ts) AS DATE)                   AS month,
        COUNT(*)                                                AS transactions,
        SUM(is_fraud)                                           AS fraud_transactions,
        100.0 * AVG(is_fraud)                                   AS fraud_rate,
        SUM(amt * is_fraud)                                     AS loss
    FROM transactions
    GROUP BY month
)
SELECT
    month,
    transactions,
    fraud_transactions,
    ROUND(fraud_rate, 3)                                        AS fraud_rate_pct,
    ROUND(loss, 0)                                              AS fraud_loss,
    ROUND(100.0 * (loss / LAG(loss) OVER (ORDER BY month) - 1), 1) AS loss_change_pct
FROM monthly
ORDER BY month;
