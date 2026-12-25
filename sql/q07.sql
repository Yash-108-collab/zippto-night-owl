WITH v AS (SELECT city, COUNT(*) n, SUM(net_revenue-rider-packaging) c FROM econ WHERE since_launch AND night GROUP BY city),
s AS (SELECT city, SUM(cost) cost FROM store_nights GROUP BY city)
SELECT city, ROUND((c-cost)/n,2) AS night_cm_per_order FROM v JOIN s USING(city) ORDER BY night_cm_per_order;
