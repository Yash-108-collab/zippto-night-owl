-- Includes repeated test-order rows; test orders are removed in the next step
SELECT COUNT(*) - COUNT(DISTINCT order_id || '|' || status) AS duplicate_rows_removed FROM stg;
