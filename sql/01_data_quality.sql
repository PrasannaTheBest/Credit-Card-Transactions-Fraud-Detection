-- Can the data be trusted? Every "bad" count should be zero.
SELECT
    COUNT(*)                                                    AS row_count,
    COUNT(*) - COUNT(DISTINCT trans_num)                        AS duplicate_ids,
    COUNT(*) FILTER (WHERE ts IS NULL OR card IS NULL
                        OR amt IS NULL OR is_fraud IS NULL)     AS rows_with_nulls,
    COUNT(*) FILTER (WHERE amt <= 0)                            AS non_positive_amounts,
    COUNT(*) FILTER (WHERE is_fraud NOT IN (0, 1))              AS invalid_labels,
    MIN(ts)                                                     AS first_transaction,
    MAX(ts)                                                     AS last_transaction
FROM transactions;
