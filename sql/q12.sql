WITH u AS (SELECT a.experiment_group g, COUNT(*) users,
  SUM((SELECT COUNT(*) FROM orders o WHERE o.customer_id=a.customer_id AND o.since_launch AND o.night)) n
  FROM experiment a GROUP BY 1),
r AS (SELECT g, users, n, 1.0*n/users AS per_user FROM u)
SELECT g AS experiment_group, users, n AS night_orders, ROUND(per_user,4) AS per_user,
  ROUND(100*(per_user/(SELECT per_user FROM r WHERE g='control')-1),2) AS lift_pct FROM r ORDER BY g DESC;
