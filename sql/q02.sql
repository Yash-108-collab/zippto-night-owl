SELECT city, ROUND(SUM(gmv-refunded),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
