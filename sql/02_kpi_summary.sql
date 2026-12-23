-- Headline numbers for the whole period.
SELECT
    COUNT(*)                                                    AS transactions,
    COUNT(DISTINCT card)                                        AS cards,
    COUNT(DISTINCT merchant)                                    AS merchants,
    SUM(is_fraud)                                               AS fraud_transactions,
    ROUND(100.0 * AVG(is_fraud), 3)                             AS fraud_rate_pct,
    ROUND(SUM(amt), 0)                                          AS total_spend,
    ROUND(SUM(amt) FILTER (WHERE is_fraud = 1), 0)              AS fraud_loss,
    ROUND(100.0 * SUM(amt) FILTER (WHERE is_fraud = 1) / SUM(amt), 2) AS fraud_loss_pct_of_spend,
    ROUND(AVG(amt) FILTER (WHERE is_fraud = 1), 2)              AS avg_fraud_amount,
    ROUND(AVG(amt) FILTER (WHERE is_fraud = 0), 2)              AS avg_genuine_amount
FROM transactions;
