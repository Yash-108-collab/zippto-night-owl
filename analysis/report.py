"""Writes report.pdf (CFO memo first). Run after run.py and experiment.py."""
import json, sqlite3, glob, textwrap, pandas as pd
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

db = sqlite3.connect("zippto.db"); r = json.load(open("outputs/experiment.json"))
ss = getSampleStyleSheet(); B = ss["BodyText"]; B.fontSize = 9.5; B.leading = 13; B.spaceAfter = 5
S = ss["Code"].clone("s", fontSize=6.3, leading=7.6, leftIndent=0)
C = B.clone("c", fontSize=8, leading=10, spaceAfter=0)
story = []
H = lambda t, l=2: story.append(Paragraph(t, ss[f"Heading{l}"]))
P = lambda t: story.append(Paragraph(t, B))
def table(rows, widths=None):
    data = [[x if not isinstance(x, str) else Paragraph(x, C) for x in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),.4,colors.grey), ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e6e6f2")), ("VALIGN",(0,0),(-1,-1),"TOP")]))
    story.extend([t, Spacer(1, 7)])
f = lambda x, d=2: f"{x:,.{d}f}"

H("CFO memo: Zippto night delivery", 1)
P("<b>Decision.</b> Nights lose money today. (1) End the night free-delivery waiver now. (2) Stop night delivery in Gurugram and Hyderabad. "
  "(3) Keep Bengaluru and Mumbai on a 4-week trial with the fee charged and 3 night stores instead of 4. Close them too if margin per night order, "
  "store cost included, is not above zero by week 4.")
H("1. Each night order loses Rs 21.52; each day order earns Rs 97.17", 3)
P("Since 28 September, 29,343 night orders lost about Rs 6.3 lakh. A night order earns Rs 48.71 before store cost, but Rs 2,300 per store per night "
  "adds about Rs 70 per order. A store needs about 47 orders a night to break even and gets 33. Weekly margin shows no move towards profit.")
H("2. Free delivery buys short-lived, unprofitable demand", 3)
P("Night orders per user rose 14.9% (95% CI 10.3% to 19.4%), but the weekly lift fell from 37% in week 1 to about 0% in week 8. "
  "Margin per night order before store cost fell from Rs 61.99 to Rs 37.26. Total margin per user, day and night before store cost, fell by Rs 7.47 (95% CI Rs 1.16 to 13.77).")
H("3. The habit argument is only partly supported", 3)
P("85.7% of night customers ordered at night at least twice, so they do come back. But they did not start ordering more in the day: "
  "their change in weekly day orders against other customers was -0.007 (95% CI -0.014 to 0.001). The waiver did not raise night conversion or day orders in a measurable way.")
H("What the trial should deliver (estimates, fee charged)", 3)
table([["City","4 stores, as now","3 stores, all orders kept","3 stores, 15% of orders lost"]] +
      [[x[0]] + [f"Rs {v:,.0f}" for v in x[2:]] for x in r["scenario"]], [100,110,130,130])
H("Risks", 3)
P("The 3-store estimates assume surviving stores can absorb demand within delivery times; this has not been tested. Demand with the fee restored is taken from the control group. "
  "Closing two cities may lose customers to competitors. Eight weeks, including a launch period, is a short history. Refunds are outside the cost sheet's margin formula; "
  "deducting them in full would take the night loss to Rs 34.44 per order.")
story.append(PageBreak())

H("Data quality", 1)
q = pd.read_csv("outputs/quality_counts.csv").iloc[0]
table([["Issue","Rows affected","Fix"],
 ["Mixed time zones (legacy_pos in UTC)", f"{q.utc_rows:,}", "Add 5h30m to rows ending in Z, before assigning night or day"],
 ["Non-standard city spellings", f"{q.nonstandard_city_rows:,}", "Map 13 spellings to 4 cities"],
 ["Duplicate rows, many across the two source systems", f"{q.duplicate_rows:,}", "Keep one row per order_id and status"],
 ["Test orders (C_TEST_QA, Rs 1)", f"{q.test_rows:,} after dedup (917 raw)", "Drop is_test = True"],
 ["Refunds as negative rows with a -R suffix", f"{q.refund_rows:,}", "Strip suffix and attach to the parent order; all matched"],
 ["Cancelled orders", f"{q.cancelled_rows:,}", "Exclude"]], [180,90,200])
table([["Stage","Rows"], ["Raw", f"{q.raw_rows:,}"], ["After removing duplicates", f"{q.after_dedup:,}"], ["After removing test orders", f"{q.after_test_removal:,}"],
       ["Delivered orders (refunds and cancellations set aside)", f"{q.delivered_orders:,}"]], [280,90])
P("Cleaning decision: duplicates are removed before test orders, so the duplicate count (3,702) includes 17 repeated test rows. Removing tests first gives 3,685; delivered orders are the same either way.")

H("Unit economics", 1)
P("Net revenue = 22% x (GMV - discount) + delivery fee. Margin = net revenue - rider cost by IST hour - Rs 7 packaging - night store cost. "
  "Store cost is Rs 2,300 x 16 night stores x 56 nights = Rs 20.6 lakh. All 896 store-nights had at least one order.")
def build(where):
    x = pd.read_sql(f"SELECT AVG(gmv) g, AVG(discount) d, AVG(net_revenue) n, AVG(rider) r, AVG(packaging) p, COUNT(*) c FROM econ WHERE since_launch AND {where}", db).iloc[0]
    st = 896*2300/x.c if where == "night" else 0
    return [x.g, x.d, x.n, x.r, x.p, st, x.n-x.r-x.p-st]
n, d = build("night"), build("NOT night")
table([["Per order (Rs)","Night","Day"]] + [[k, f(a), f(b)] for k,a,b in zip(["GMV","Discount","Net revenue","Rider","Packaging","Night store","Contribution margin"], n, d)], [180,90,90])
bands = pd.read_sql("""SELECT city, CASE WHEN hour<4 THEN 'Night 00-04' WHEN hour<12 THEN 'Morning 04-12' WHEN hour<17 THEN 'Afternoon 12-17' ELSE 'Evening 17-24' END band,
 AVG(net_revenue-rider-packaging) m, COUNT(*) c FROM econ WHERE since_launch GROUP BY 1,2""", db)
stores = pd.read_sql("SELECT city, SUM(cost) s FROM store_nights GROUP BY 1", db).set_index("city").s
bands.loc[bands.band.str.startswith("Night"), "m"] -= bands.city.map(stores)/bands.c
p = bands.pivot(index="city", columns="band", values="m")[["Night 00-04","Morning 04-12","Afternoon 12-17","Evening 17-24"]]
table([["Margin per order, Rs"]+list(p.columns)] + [[i]+[f(v) for v in row] for i,row in p.iterrows()], [110,90,90,90,90])
P("Refund sensitivity (night / day margin per order): " + "; ".join(f"{a}: {b:.2f} / {c:.2f}" for a,b,c in r["sens"]) + ".")

H("The 12 business questions", 1)
ans = ["316,981", "1. Bengaluru Rs 32,123,772<br/>2. Mumbai Rs 29,164,027<br/>3. Gurugram Rs 17,017,373<br/>4. Hyderabad Rs 16,815,853", "16.89%",
 "Night Rs 475.08<br/>Day Rs 575.30", "Night 80.31%<br/>Day 66.58%", "Night -Rs 21.52<br/>Day Rs 97.17", "Hyderabad (-Rs 52.14)", "85.72% (7,687 of 8,968)",
 "Night 2.719%<br/>Day 1.810%", "3,702", "102,224", "Free 0.7467<br/>Control 0.6501<br/>Lift 14.85%"]
names = ["Delivered orders","Net GMV by city","Night share","AOV","On-time","Margin per order","Worst city, night","Night repeat","Refund rate","Duplicates","UTC rows","Night orders per user"]
rows = [["Question","Answer","Query (runs on the tables built by sql/01_clean.sql)"]]
for i,(nm,a) in enumerate(zip(names,ans),1):
    sql = "\n".join(w for line in open(f"sql/q{i:02d}.sql").read().splitlines() for w in textwrap.wrap(line, 72, subsequent_indent="  "))
    rows.append([f"<b>Q{i}</b> {nm}", a, Preformatted(sql, S)])
table(rows, [75,110,300])

H("Experiment: free delivery against control", 1)
H("Randomisation", 3)
table([["Check","Control","Free","p"]] + [[a,b,c,f(p,3)] for a,b,c,p in r["balance"]], [180,80,80,60])
P(f"Group sizes, city mix and pre-launch behaviour balance. Tenure differs by 3 days (p = 0.009), too small to matter: adjusting for tenure and pre-launch orders and GMV gives a lift of {r['adjusted_lift_pct']:.2f}% against 14.85% unadjusted.")
H("Effects over 8 weeks (all assigned users)", 3)
table([["Metric","Control","Free","Difference (95% CI)","p"]] + [[m, f(a,3), f(b,3), f"{d:,.3f} ({lo:,.3f} to {hi:,.3f})", "&lt;0.001" if p<.001 else f(p,3)] for m,a,b,d,lo,hi,p in r["effects"]], [160,55,55,155,45])
H("Novelty effect", 3)
table([["Week","Control orders/user","Free orders/user","Lift %","95% CI %"]] + [[str(int(w)), f(a,4), f(b,4), f(l,1), f"{lo:.1f} to {hi:.1f}"] for w,a,b,l,lo,hi in r["weekly"]], [50,100,100,60,100])
P("<b>Could the result be wrong?</b> The 8-week average overstates the lasting effect. A single week has a wide interval, so week 8 does not prove the lift is exactly zero. "
  "Waived users also saw a different price only at night, so results do not carry over to other fee levels. Several metrics were tested with no multiple-comparison correction; "
  "the total-margin result (p = 0.02) is the most fragile.")

H("Bonus 1: do night users order more by day?", 1)
h = r["day_halo"]
P(f"Night users ({h['adopters']:,}) placed {h['naive_adopter']:.3f} day orders a week after launch and other users ({h['others']:,}) {h['naive_other']:.3f}. "
  f"Before launch: {h['pre_adopter']:.3f} and {h['pre_other']:.3f}. Difference in change: {h['did']:.3f} (95% CI {h['lo']:.3f} to {h['hi']:.3f}). No evidence of a day-time halo. "
  "Night users chose themselves, so this comparison is observational.")
H("Bonus 2: 4-week night demand forecast", 1)
table([["Week","Orders","Approximate range"]] + [[w, f(v,0), f"{lo:,.0f} to {hi:,.0f}"] for w,v,lo,hi in r["forecast"]], [140,80,140])
P(f"Weekday pattern times the recent level, all cities, with the current waiver still running. Back-test error on the last 14 days: {r['mape']:.1f}% against {r['mape_naive']:.1f}% for repeating the last week. "
  "The model is flat by design and does not cover holidays or policy changes; the range comes from daily back-test errors and is indicative only.")

H("AI judgment", 1)
P("<b>Where AI helped:</b> an AI assistant (Claude) profiled the data, drafted the SQL, experiment analysis, dashboard and this report.")
P("<b>How it was checked:</b> row counts were reconciled at each cleaning stage; duplicate pairs were compared field by field after time-zone and city fixes; "
  "dashboard totals were compared with the SQL answers.")
P("<b>Where it was wrong:</b> the first refund join matched order_id directly and found all 10,005 refunds unmatched. Refund IDs carry a -R suffix; the join was fixed and every refund then matched. "
  "Left unnoticed, refunds would have been zero.")
SimpleDocTemplate("report.pdf", pagesize=A4, leftMargin=50, rightMargin=50, topMargin=34, bottomMargin=34, title="Zippto Night Owl report").build(story)
