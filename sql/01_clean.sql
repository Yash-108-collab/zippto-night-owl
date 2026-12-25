-- Staging: IST timestamps (legacy_pos rows are UTC, marked with Z) and one spelling per city
DROP TABLE IF EXISTS stg;
CREATE TABLE stg AS
SELECT order_id, customer_id, store_id, status,
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z'
    THEN datetime(replace(replace(created_at,'T',' '),'Z',''),'+330 minutes')
    ELSE datetime(created_at) END AS ts,
  CAST(gmv AS REAL) gmv, CAST(discount AS REAL) discount, CAST(delivery_fee AS REAL) delivery_fee,
  NULLIF(promo_code,'') promo_code, CAST(promised_minutes AS REAL) promised,
  CAST(NULLIF(delivered_minutes,'') AS REAL) delivered, is_test
FROM raw_orders;

-- Keep one row per (order_id, status), then drop test orders
DROP TABLE IF EXISTS dedup;
CREATE TABLE dedup AS SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id, status ORDER BY ts) rn FROM stg) WHERE rn = 1;
DELETE FROM dedup WHERE is_test = 'True';

-- Refund rows are '<order_id>-R' with negative GMV
DROP TABLE IF EXISTS refunds;
CREATE TABLE refunds AS
SELECT replace(order_id,'-R','') order_id, SUM(-gmv) refunded FROM dedup WHERE status='REFUNDED' GROUP BY 1;
CREATE UNIQUE INDEX ix_ref ON refunds(order_id);

-- One row per delivered order; night/launch flags come from the parent order's time
DROP TABLE IF EXISTS orders;
CREATE TABLE orders AS
SELECT d.order_id, d.customer_id, d.store_id, d.city, d.ts,
  CAST(strftime('%H',d.ts) AS INT) hour,
  CAST(strftime('%H',d.ts) AS INT) < 4 AS night,
  d.ts >= '2026-09-28 00:00:00' AS since_launch,
  d.gmv, d.discount, d.delivery_fee, d.promo_code,
  d.delivered <= d.promised AS on_time,
  COALESCE(r.refunded,0) refunded
FROM dedup d LEFT JOIN refunds r USING(order_id) WHERE d.status='DELIVERED';
CREATE INDEX ix_o ON orders(since_launch, night, store_id);

-- Every night-enabled store x every night since launch (empty nights still cost money)
DROP TABLE IF EXISTS store_nights;
CREATE TABLE store_nights AS
WITH RECURSIVE n(d) AS (SELECT '2026-09-28' UNION ALL SELECT date(d,'+1 day') FROM n
  WHERE d < (SELECT date(MAX(ts)) FROM orders))
SELECT s.store_id, s.city, n.d AS night_date, (SELECT night_store_cost FROM costs) cost
FROM stores s CROSS JOIN n WHERE s.night_enabled='True';

-- Contribution before night store cost
DROP VIEW IF EXISTS econ;
CREATE VIEW econ AS
SELECT o.*, (SELECT gross_margin FROM costs)*(gmv-discount)+delivery_fee AS net_revenue,
  r.rider_cost_per_order AS rider, (SELECT packaging FROM costs) AS packaging
FROM orders o JOIN rider_cost r ON r.hour=o.hour;
