"""Dashboard calculations, kept free of Streamlit so they can be tested."""
import pandas as pd
from pathlib import Path

HERE = Path(__file__).parent
BANDS = {"Night 00-04": range(0, 4), "Morning 04-12": range(4, 12),
         "Afternoon 12-17": range(12, 17), "Evening 17-24": range(17, 24)}

def week_of(s):
    return (s - pd.Timestamp("2026-08-03")).dt.days // 7 + 1

def load():
    o = pd.read_csv(HERE / "orders.csv.gz", parse_dates=["ts"])
    o["week"] = week_of(o.ts)
    o["band"] = o.hour.map({h: b for b, r in BANDS.items() for h in r})
    sn = pd.read_csv(HERE / "store_nights.csv", parse_dates=["night_date"])
    sn["week"] = week_of(sn.night_date)
    return o, sn

def apply(o, sn, cities, bands, weeks, groups, store=None):
    """Return (orders in view, all orders in the same place and time, store-night rows)."""
    def place(d):
        m = d.city.isin(cities) & d.week.between(*weeks)
        return d[m & (d.store_id == store)] if store else d[m]
    base = place(o)
    return base[base.band.isin(bands) & base.grp.isin(groups)], base, place(sn)

def kpis(f, base, sn):
    n = len(f)
    if n == 0:
        return None
    # Store cost is shared pro rata when hour band or group filters keep only some night orders
    all_night = base.night.sum()
    store = sn.cost.sum() * (f.night.sum() / all_night) if all_night else 0
    night = f[f.night == 1].groupby("customer_id").size()
    return {"Orders": n, "Net GMV": (f.gmv - f.refunded).sum(), "AOV": f.gmv.mean(),
        "Margin per order": ((f.net_revenue - f.rider - f.packaging).sum() - store) / n,
        "Night repeat rate %": 100 * (night >= 2).mean() if len(night) else None,
        "On-time %": 100 * f.on_time.mean()}

def breakdown(o, sn, col, cities, bands, weeks, groups, store=None):
    f, base, s = apply(o, sn, cities, bands, weeks, groups, store)
    rows = []
    for key, part in f.groupby(col):
        b = base if col == "band" else base[base[col] == key]
        sk = s if col == "band" else s[s[col] == key]
        rows.append({col: key, **kpis(part, b, sk)})
    return pd.DataFrame(rows)
