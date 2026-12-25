SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
