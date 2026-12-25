WITH c AS (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch AND night GROUP BY customer_id)
SELECT COUNT(*) AS night_customers, SUM(n>=2) AS repeaters, ROUND(100.0*AVG(n>=2),2) AS repeat_pct FROM c;
