SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(100.0*SUM(refunded)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
