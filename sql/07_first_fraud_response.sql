-- How much loss comes after the first fraud on a card?
-- This is the most that could be saved by blocking a card as soon as its first fraud is confirmed.
WITH ordered AS (
    SELECT card, amt, ts,
        ROW_NUMBER() OVER (PARTITION BY card ORDER BY ts, trans_num) AS fraud_number,
        MIN(ts)      OVER (PARTITION BY card)                        AS first_fraud_ts
    FROM transactions
    WHERE is_fraud = 1
)
SELECT
    COUNT(DISTINCT card)                                        AS cards_with_fraud,
    ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT card), 1)             AS frauds_per_card,
    ROUND(SUM(amt), 0)                                          AS total_loss,
    ROUND(100.0 * SUM(amt) FILTER (WHERE fraud_number > 1) / SUM(amt), 1)
                                                                AS pct_loss_after_first_fraud,
    ROUND(100.0 * SUM(amt) FILTER (WHERE ts > first_fraud_ts + INTERVAL 1 HOUR) / SUM(amt), 1)
                                                                AS pct_loss_over_1h_after_first,
    ROUND(100.0 * SUM(amt) FILTER (WHERE ts > first_fraud_ts + INTERVAL 24 HOUR) / SUM(amt), 1)
                                                                AS pct_loss_over_24h_after_first
FROM ordered;
