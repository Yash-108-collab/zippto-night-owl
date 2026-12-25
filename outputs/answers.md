## Q1

```
 delivered_orders
           316981
```

```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

## Q2

```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```

```sql
SELECT city, ROUND(SUM(gmv-refunded),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

## Q3

```
 night_share_pct
           16.89
```

```sql
SELECT ROUND(100.0*AVG(night),2) AS night_share_pct FROM orders WHERE since_launch;
```

## Q4

```
 band    aov
night 475.08
  day 575.30
```

```sql
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
```

## Q5

```
 band  on_time_pct
night        80.31
  day        66.58
```

```sql
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
```

## Q6

```
 band  cm_per_order
night        -21.52
  day         97.17
```

```sql
WITH v AS (
  SELECT night, COUNT(*) n, SUM(net_revenue-rider-packaging) c FROM econ WHERE since_launch GROUP BY night)
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band,
  ROUND((c - CASE night WHEN 1 THEN (SELECT SUM(cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order
FROM v ORDER BY night DESC;
```

## Q7

```
     city  night_cm_per_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```

```sql
WITH v AS (SELECT city, COUNT(*) n, SUM(net_revenue-rider-packaging) c FROM econ WHERE since_launch AND night GROUP BY city),
s AS (SELECT city, SUM(cost) cost FROM store_nights GROUP BY city)
SELECT city, ROUND((c-cost)/n,2) AS night_cm_per_order FROM v JOIN s USING(city) ORDER BY night_cm_per_order;
```

## Q8

```
 night_customers  repeaters  repeat_pct
            8968       7687       85.72
```

```sql
WITH c AS (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch AND night GROUP BY customer_id)
SELECT COUNT(*) AS night_customers, SUM(n>=2) AS repeaters, ROUND(100.0*AVG(n>=2),2) AS repeat_pct FROM c;
```

## Q9

```
 band  refund_rate_pct
night            2.719
  day            1.810
```

```sql
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(100.0*SUM(refunded)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
```

## Q10

```
 duplicate_rows_removed
                   3702
```

```sql
-- Includes repeated test-order rows; test orders are removed in the next step
SELECT COUNT(*) - COUNT(DISTINCT order_id || '|' || status) AS duplicate_rows_removed FROM stg;
```

## Q11

```
 utc_rows
   102224
```

```sql
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
```

## Q12

```
experiment_group  users  night_orders  per_user  lift_pct
   free_delivery  21098         15754    0.7467     14.85
         control  20902         13589    0.6501      0.00
```

```sql
WITH u AS (SELECT a.experiment_group g, COUNT(*) users,
  SUM((SELECT COUNT(*) FROM orders o WHERE o.customer_id=a.customer_id AND o.since_launch AND o.night)) n
  FROM experiment a GROUP BY 1),
r AS (SELECT g, users, n, 1.0*n/users AS per_user FROM u)
SELECT g AS experiment_group, users, n AS night_orders, ROUND(per_user,4) AS per_user,
  ROUND(100*(per_user/(SELECT per_user FROM r WHERE g='control')-1),2) AS lift_pct FROM r ORDER BY g DESC;
```

