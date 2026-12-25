SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
