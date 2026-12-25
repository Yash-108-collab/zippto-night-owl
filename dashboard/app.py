import json
import pandas as pd
import streamlit as st
from metrics import HERE, BANDS, load, apply, kpis, breakdown

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
data = st.cache_data(load)
o, sn = data()

st.title("Do Zippto’s night orders make money?")
st.caption("Cleaned, delivered orders, 3 Aug to 22 Nov 2026. Night is 00:00–04:00 IST and launched 28 Sep (week 9).")

sb = st.sidebar
cities = sb.multiselect("City", sorted(o.city.unique()), sorted(o.city.unique()))
bands = sb.multiselect("Hour band", list(BANDS), list(BANDS))
weeks = sb.slider("Week", 1, 16, (9, 16))
names = {"Free delivery": "free_delivery", "Control": "control"}
groups = [names[g] for g in sb.multiselect("Experiment group", list(names), list(names))]

def show(df):
    display_df = df.copy()
    numeric_cols = display_df.select_dtypes(include="number").columns
    display_df[numeric_cols] = display_df[numeric_cols].round(2)
    st.dataframe(display_df, hide_index=True, width="stretch")

f, base, s = apply(o, sn, cities, bands, weeks, groups)
k = kpis(f, base, s)
if k is None:
    st.info("No orders match. Add a city, hour band or group in the sidebar.")
    st.stop()
fmt = {
    "Orders": "{:,.0f}",
    "Net GMV": "₹{:,.0f}",
    "AOV": "₹{:,.0f}",
    "Margin per order": "₹{:.2f}",
    "Night repeat rate %": "{:.1f}%",
    "On-time %": "{:.1f}%"
}
for i, (name, v) in enumerate(k.items()):
    if i % 3 == 0:
        cols = st.columns(3)
    cols[i % 3].metric(name.replace(" %", ""), "n/a" if v is None else fmt[name].format(v))
st.caption("Margin includes night store cost. With an hour band or group filter, that cost is shared by night-order count.")

tab1, tab2, tab3, tab4 = st.tabs(["Drill-down", "Weekly trend", "Experiment", "Forecast"])
with tab1:
    st.subheader("By city and hour band")
    show(breakdown(o, sn, "city", cities, bands, weeks, groups))
    show(breakdown(o, sn, "band", cities, bands, weeks, groups))
    city = st.selectbox("Open a city", cities)
    show(breakdown(o, sn, "store_id", [city], bands, weeks, groups))
    in_city = sorted(f[f.city == city].store_id.unique())
    if in_city:
        store = st.selectbox("Open a store", in_city)
        st.write("Latest 200 orders in this view")
        show(f[f.store_id == store].sort_values("ts", ascending=False).head(200)
             [["order_id", "ts", "band", "grp", "gmv", "discount", "net_revenue", "rider", "on_time", "refunded"]])
with tab2:
    wk = breakdown(o, sn, "week", cities, bands, weeks, groups).set_index("week")
    for col in ["Orders", "Margin per order", "On-time %"]:
        st.subheader(col)
        st.line_chart(wk[col])
with tab3:
    st.caption("Fixed to all assigned users since launch. Sidebar filters do not apply here.")
    r = json.loads((HERE.parent / "outputs" / "experiment.json").read_text())
    show(pd.DataFrame(r["effects"], columns=["Metric", "Control", "Free delivery", "Difference", "95% low", "95% high", "p"]))
    w = pd.DataFrame(r["weekly"], columns=["Week since launch", "Control", "Free", "Lift %", "95% low", "95% high"])
    st.subheader("Lift in night orders per user, by week")
    st.line_chart(w.set_index("Week since launch")[["Lift %", "95% low", "95% high"]])
with tab4:
    st.caption("All cities, all night orders. Weekday pattern times the average level of the last 4 weeks.")
    st.line_chart(pd.read_csv(HERE / "forecast.csv", index_col="date"))
