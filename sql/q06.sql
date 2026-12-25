WITH v AS (
  SELECT night, COUNT(*) n, SUM(net_revenue-rider-packaging) c FROM econ WHERE since_launch GROUP BY night)
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band,
  ROUND((c - CASE night WHEN 1 THEN (SELECT SUM(cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order
FROM v ORDER BY night DESC;
