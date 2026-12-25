"""Experiment readout and bonus analyses. Run after run.py."""
import sqlite3, json, numpy as np, pandas as pd
from scipy import stats

db = sqlite3.connect("zippto.db")
a = pd.read_sql("SELECT e.customer_id, e.experiment_group g, c.city, c.signup_date FROM experiment e JOIN customers c USING(customer_id)", db)
o = pd.read_sql("SELECT *, net_revenue-rider-packaging AS cm FROM econ", db, parse_dates=["ts"])
T = a.g == "free_delivery"
res = {}

# Randomisation checks (all measured before launch)
pre = o[o.since_launch == 0].groupby("customer_id").agg(pre_orders=("gmv","size"), pre_gmv=("gmv","sum"))
a = a.join(pre, on="customer_id").fillna({"pre_orders":0, "pre_gmv":0})
a["tenure_days"] = (pd.Timestamp("2026-09-28") - pd.to_datetime(a.signup_date)).dt.days
res["balance"] = [["Sample ratio (chi-square)", f"{(~T).sum()}", f"{T.sum()}", stats.chisquare([(~T).sum(), T.sum()]).pvalue],
                  ["City mix (chi-square)", "-", "-", stats.chi2_contingency(pd.crosstab(a.city, a.g))[1]]]
for col in ["pre_orders","pre_gmv","tenure_days"]:
    res["balance"].append([{"pre_orders":"Pre-launch orders","pre_gmv":"Pre-launch GMV (Rs)","tenure_days":"Tenure (days)"}[col], f"{a[col][~T].mean():.2f}", f"{a[col][T].mean():.2f}", stats.ttest_ind(a[col][T], a[col][~T], equal_var=False).pvalue])

# Per-user outcomes since launch (every assigned user counts, including zeros)
s = o[o.since_launch == 1]; n = s[s.night == 1]; d = s[s.night == 0]
def per(x, col=None):
    g = x.groupby("customer_id")
    return (g.size() if col is None else g[col].sum()).reindex(a.customer_id, fill_value=0).values.astype(float)
u = pd.DataFrame({"night_orders":per(n), "night_gmv":per(n,"gmv"), "night_cm":per(n,"cm"),
                  "day_orders":per(d), "day_cm":per(d,"cm")})
u["converted"] = (u.night_orders > 0).astype(float)
u["total_cm"] = u.night_cm + u.day_cm
u["T"] = T.values
t, c = u[u["T"]], u[~u["T"]]
def mean_diff(name, col):
    x, y = t[col].values, c[col].values
    diff = x.mean()-y.mean(); se = np.sqrt(x.var(ddof=1)/len(x)+y.var(ddof=1)/len(y))
    return [name, y.mean(), x.mean(), diff, diff-1.96*se, diff+1.96*se, 2*stats.norm.sf(abs(diff/se))]
def ratio(name, num, den):
    # delta method: ratio of per-user totals, users are the unit
    out = []
    for g in (c, t):
        x, y = g[num].values, g[den].values; r = x.sum()/y.sum()
        out.append((r, np.var(x-r*y, ddof=1)/len(x)/y.mean()**2))
    diff = out[1][0]-out[0][0]; se = np.sqrt(out[0][1]+out[1][1])
    return [name, out[0][0], out[1][0], diff, diff-1.96*se, diff+1.96*se, 2*stats.norm.sf(abs(diff/se))]
res["effects"] = [
  mean_diff("Night conversion (share ordering)", "converted"),
  mean_diff("Night orders per user", "night_orders"),
  ratio("Night AOV (Rs)", "night_gmv", "night_orders"),
  ratio("Night margin per order, before store cost (Rs)", "night_cm", "night_orders"),
  mean_diff("Night margin per user, before store cost (Rs)", "night_cm"),
  mean_diff("Day orders per user", "day_orders"),
  mean_diff("Total margin per user, before store cost (Rs)", "total_cm")]

# Novelty: weekly lift in night orders per user
n = n.assign(week=((n.ts - pd.Timestamp("2026-09-28")).dt.days//7)+1)
wk = []
for w in range(1,9):
    v = per(n[n.week == w]); x, y = v[T.values], v[~T.values]
    diff = x.mean()-y.mean(); se = np.sqrt(x.var(ddof=1)/len(x)+y.var(ddof=1)/len(y))
    wk.append([w, y.mean(), x.mean(), 100*diff/y.mean(), 100*(diff-1.96*se)/y.mean(), 100*(diff+1.96*se)/y.mean()])
res["weekly"] = wk

# Incremental economics of the waiver over 8 weeks, per 1,000 assigned users
res["incremental_per_1000"] = 1000*res["effects"][-1][3]

# Refund sensitivity on headline margin
cost = pd.read_sql("SELECT SUM(cost) c FROM store_nights", db).c[0]
res["sens"] = []
for label, share in [("Cost sheet (refunds ignored)",0), ("Lose 22% margin on refunded GMV",.22), ("Lose 100% of refunded GMV",1)]:
    row=[label]
    for flag, fixed in [(1,cost),(0,0)]:
        x = s[s.night == flag]; row.append((x.cm.sum()-share*x.refunded.sum()-fixed)/len(x))
    res["sens"].append(row)

# Break-even night orders per store per night
nn = s[s.night == 1]
res["night_cm_before_store"] = nn.cm.mean()
res["orders_per_store_night"] = len(nn)/896
res["breakeven_orders"] = 2300/nn.cm.mean()
free = nn[nn.customer_id.isin(a.customer_id[T])]; paid = nn[nn.customer_id.isin(a.customer_id[~T])]
res["cm_free"], res["cm_paid"] = free.cm.mean(), paid.cm.mean()

# Store-night level by week: is the night business growing into profit?
wn = nn.assign(week=((nn.ts - pd.Timestamp("2026-09-28")).dt.days//7)+1).groupby("week").agg(orders=("cm","size"), cm=("cm","sum"))
res["weekly_cm"] = [[int(w), int(r.orders), (r.cm-cost/8)/r.orders] for w, r in wn.iterrows()]

# Bonus 1: do night users order more by day?
users = a.set_index("customer_id")
dd = o[o.night == 0].groupby(["customer_id","since_launch"]).size().unstack(fill_value=0).reindex(users.index, fill_value=0)
adopt = users.index.isin(n.customer_id)
chg = dd[1]/8 - dd[0]/8
x, y = chg[adopt], chg[~adopt]
did = x.mean()-y.mean(); se = np.sqrt(x.var()/len(x)+y.var()/len(y))
res["day_halo"] = {"adopters":int(adopt.sum()), "others":int((~adopt).sum()),
  "naive_adopter":dd[1][adopt].mean()/8, "naive_other":dd[1][~adopt].mean()/8,
  "pre_adopter":dd[0][adopt].mean()/8, "pre_other":dd[0][~adopt].mean()/8,
  "did":did, "lo":did-1.96*se, "hi":did+1.96*se}

# Bonus 2: 4-week night demand forecast (weekday factor x recent level), back-tested on the last 2 weeks
daily = n.groupby(n.ts.dt.normalize()).size().asfreq("D", fill_value=0)
def fc(train, h):
    dow = train.groupby(train.index.dayofweek).mean()/train.mean()
    level = (train/dow.reindex(train.index.dayofweek).values).iloc[-28:].mean()
    idx = pd.date_range(train.index[-1]+pd.Timedelta(days=1), periods=h)
    return pd.Series(level*dow.reindex(idx.dayofweek).values, index=idx)
train, test = daily[:-14], daily[-14:]
p = fc(train, 14)
res["mape"] = float((abs(p-test)/test).mean()*100)
res["mape_naive"] = float((abs(np.tile(train[-7:].values,2)-test.values)/test.values).mean()*100)
f = fc(daily, 28)
q = np.quantile(abs(p-test)/p, .9)
res["forecast"] = [[f"Week {i+1} from {f.index[i*7]:%d %b}", f[i*7:(i+1)*7].sum(), f[i*7:(i+1)*7].sum()*(1-q), f[i*7:(i+1)*7].sum()*(1+q)] for i in range(4)]
pd.DataFrame({"date":f.index, "forecast_orders":f.values.round(1)}).to_csv("dashboard/forecast.csv", index=False)
# Is the lift driven by the small tenure gap? Regression adjustment on pre-launch covariates
X = np.column_stack([np.ones(len(a)), T.astype(float)] + [a[k]-a[k].mean() for k in ["tenure_days","pre_orders","pre_gmv"]])
res["adjusted_lift_pct"] = 100*np.linalg.lstsq(X.astype(float), u.night_orders.values, rcond=None)[0][1]/c.night_orders.mean()

# Scenario: fee back for everyone, demand falls to the control group's rate. How many night stores can each city carry?
share = a.city.value_counts()/len(a)
ctrl = n[n.customer_id.isin(a.customer_id[~T])]
rate = ctrl.groupby("city").size()/a[~T].city.value_counts()/56       # night orders per user per night
cm_paid_city = ctrl.groupby("city").cm.mean()
res["scenario"] = []
for city in ["Bengaluru","Mumbai","Gurugram","Hyderabad"]:
    orders = rate[city]*(a.city==city).sum(); m = cm_paid_city[city]
    row = [city, orders, (m*orders-4*2300)/orders]
    row += [(m*orders*keep-3*2300)/(orders*keep) for keep in (1.0, 0.85)]
    res["scenario"].append(row)

json.dump(res, open("outputs/experiment.json","w"), indent=1, default=float)
for k, v in res.items():
    print(k); print(pd.DataFrame(v).to_string() if isinstance(v, list) else v)
