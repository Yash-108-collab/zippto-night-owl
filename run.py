"""Build zippto.db from data/, run the 12 queries, export tables for the dashboard."""
import json, sqlite3, glob, pandas as pd

db = sqlite3.connect("zippto.db")
def load(path, name):
    pd.read_csv(path, dtype=str, keep_default_na=False).to_sql(name, db, index=False, if_exists="replace")
for f, n in [("orders", "raw_orders"), ("stores", "stores"), ("experiment_assignment", "experiment"), ("customers", "customers")]:
    load(f"data/{f}.csv", n)
pd.read_csv("data/cost_rider_by_hour.csv").to_sql("rider_cost", db, index=False, if_exists="replace")
c = json.load(open("data/cost_sheet.json"))
pd.DataFrame([{"gross_margin": c["gross_margin_on_goods"], "packaging": c["packaging_cost_per_order"],
               "night_store_cost": c["night_store_cost_per_store_per_night_inr"]}]).to_sql("costs", db, index=False, if_exists="replace")
db.execute("CREATE INDEX IF NOT EXISTS ix_exp ON experiment(customer_id)")
db.executescript(open("sql/01_clean.sql").read())
db.execute("CREATE INDEX ix_cu ON orders(customer_id)")

with open("outputs/answers.md", "w") as out:
    for f in sorted(glob.glob("sql/q*.sql")):
        r = pd.read_sql(open(f).read(), db)
        head = f"## Q{int(f[-6:-4])}"
        print(head); print(r.to_string(index=False))
        out.write(f"{head}\n\n```\n{r.to_string(index=False)}\n```\n\n```sql\n{open(f).read()}```\n\n")

o = pd.read_sql("""SELECT e.order_id,e.customer_id,e.store_id,e.city,e.ts,e.hour,e.night,e.since_launch,e.gmv,e.discount,
 e.on_time,e.refunded,e.net_revenue,e.rider,e.packaging,a.experiment_group AS grp
 FROM econ e LEFT JOIN experiment a USING(customer_id)""", db)
o.round(3).to_csv("dashboard/orders.csv.gz", index=False)
pd.read_sql("SELECT * FROM store_nights", db).to_csv("dashboard/store_nights.csv", index=False)
db.commit()
checks = pd.read_sql("""SELECT (SELECT COUNT(*) FROM raw_orders) raw_rows,
 (SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z') utc_rows,
 (SELECT COUNT(*) FROM raw_orders WHERE city NOT IN ('Mumbai','Bengaluru','Gurugram','Hyderabad')) nonstandard_city_rows,
 (SELECT COUNT(*) FROM stg WHERE city IS NULL) unmapped_city,
 (SELECT COUNT(*) FROM stg) - (SELECT COUNT(DISTINCT order_id||status) FROM stg) duplicate_rows,
 (SELECT COUNT(DISTINCT order_id||status) FROM stg) after_dedup,
 (SELECT COUNT(DISTINCT order_id||status) FROM stg WHERE is_test='True') test_rows,
 (SELECT COUNT(*) FROM dedup) after_test_removal,
 (SELECT COUNT(*) FROM dedup WHERE status='CANCELLED') cancelled_rows,
 (SELECT COUNT(*) FROM dedup WHERE status='REFUNDED') refund_rows,
 (SELECT COUNT(*) FROM refunds WHERE order_id NOT IN (SELECT order_id FROM orders)) unmatched_refunds,
 (SELECT COUNT(*) FROM orders) delivered_orders,
 (SELECT COUNT(*) FROM store_nights) store_nights""", db)
checks.to_csv("outputs/quality_counts.csv", index=False)
print(checks.T)
