-- Load both CSV files into one typed table.
-- Personal fields (name, street) are left out because no question here needs them.
-- The simulator prefixes every merchant name with "fraud_"; it is not a label, so strip it.
CREATE OR REPLACE TABLE transactions AS
SELECT
    trans_num,
    CAST(trans_date_trans_time AS TIMESTAMP)        AS ts,
    CAST(cc_num AS VARCHAR)                         AS card,
    regexp_replace(merchant, '^fraud_', '')         AS merchant,
    category,
    CAST(amt AS DOUBLE)                             AS amt,
    state,
    CAST(lat AS DOUBLE)                             AS lat,
    CAST("long" AS DOUBLE)                          AS lon,
    CAST(merch_lat AS DOUBLE)                       AS merch_lat,
    CAST(merch_long AS DOUBLE)                      AS merch_lon,
    CAST(is_fraud AS INTEGER)                       AS is_fraud
FROM read_csv(['{train}', '{test}'], header = true, all_varchar = true);
