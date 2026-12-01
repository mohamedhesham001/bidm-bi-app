"""Egypt Retail Executive BI Dashboard (BIDM Section 5 - Assignment 3)."""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Egypt Retail BI Dashboard", page_icon="📊", layout="wide")

DATA_PATH = Path(__file__).parent / "data" / "egypt_retail_sales.csv"  # relative path, no local drive
MARGIN_TARGET = 24.0  # business target in %


# ------------------------------------------------------------------ data
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    df["Month"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    return df


def kpis(d: pd.DataFrame) -> dict:
    rev, prof = d["Revenue_EGP"].sum(), d["Profit_EGP"].sum()
    return {
        "revenue": rev,
        "profit": prof,
        "margin": prof / rev * 100 if rev else 0.0,
        "units": d["Units"].sum(),
        "sat": d["Satisfaction"].mean() if len(d) else 0.0,
    }


def pct_delta(now: float, before: float) -> str | None:
    return None if not before else f"{(now - before) / before * 100:+.1f}% vs prev. period"


df = load_data()

# --------------------------------------------------------------- sidebar
st.sidebar.header("🔎 OLAP Filters (Slice & Dice)")
min_d, max_d = df["Date"].min().date(), df["Date"].max().date()
date_range = st.sidebar.date_input("Date range", (min_d, max_d), min_value=min_d, max_value=max_d)
branches = st.sidebar.multiselect("Branch", sorted(df["Branch"].unique()), default=sorted(df["Branch"].unique()))
categories = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
channels = st.sidebar.multiselect("Channel", sorted(df["Channel"].unique()), default=sorted(df["Channel"].unique()))

st.title("📊 Egypt Retail — Executive BI Dashboard")
st.caption("Interactive OLAP-style analysis: slice, dice, roll-up and drill down across Branch × Category × Channel × Time.")

# Empty-state handling
if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Select both a start and an end date to continue.")
    st.stop()
if not (branches and categories and channels):
    st.warning("⚠️ Pick at least one Branch, Category and Channel in the sidebar.")
    st.stop()

start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
dims = df["Branch"].isin(branches) & df["Category"].isin(categories) & df["Channel"].isin(channels)
cur = df[dims & df["Date"].between(start, end)]
span = (end - start).days + 1
prev = df[dims & df["Date"].between(start - pd.Timedelta(days=span), start - pd.Timedelta(days=1))]

if cur.empty:
    st.warning("No data matches these filters. Try widening the date range or selecting more options.")
    st.stop()

# ------------------------------------------------------------------ KPIs
k, p = kpis(cur), kpis(prev)
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue", f"EGP {k['revenue']/1e6:,.2f}M", pct_delta(k["revenue"], p["revenue"]))
c2.metric("Net Profit", f"EGP {k['profit']/1e6:,.2f}M", pct_delta(k["profit"], p["profit"]))
c3.metric("Profit Margin", f"{k['margin']:.1f}%", f"{k['margin'] - MARGIN_TARGET:+.1f} pts vs {MARGIN_TARGET:.0f}% target")
c4.metric("Units Sold", f"{k['units']:,.0f}", pct_delta(k["units"], p["units"]))
c5.metric("Avg Satisfaction", f"{k['sat']:.2f} / 5", f"{k['sat'] - p['sat']:+.2f}" if p["sat"] else None)

# ------------------------------------------------- automated insight callout
by_bc = cur.groupby(["Branch", "Category"], as_index=False).agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
by_bc["Margin"] = by_bc["Profit"] / by_bc["Revenue"] * 100
top = by_bc.loc[by_bc["Revenue"].idxmax()]
low = by_bc.loc[by_bc["Margin"].idxmin()]
best_ch = cur.groupby("Channel")["Revenue_EGP"].sum().idxmax()
msg = (
    f"**Insight:** {top['Branch']} · {top['Category']} is the biggest revenue driver "
    f"(EGP {top['Revenue']/1e6:,.2f}M). {best_ch} is the strongest channel. "
    f"Lowest margin: {low['Branch']} · {low['Category']} at {low['Margin']:.1f}%."
)
if k["margin"] >= MARGIN_TARGET:
    st.success("✅ " + msg + f" Overall margin meets the {MARGIN_TARGET:.0f}% target.")
else:
    st.warning("⚠️ " + msg + f" Overall margin is below the {MARGIN_TARGET:.0f}% target.")
if p["revenue"] and k["revenue"] < p["revenue"] * 0.95:
    st.error("🔻 Revenue fell more than 5% versus the previous period — investigate with the Drill-Down tab.")

# ---------------------------------------------------------------- visuals
tab1, tab2, tab3, tab4 = st.tabs(["📈 Trend", "🏬 Comparison", "🫧 Relationship", "🔍 Drill-Down"])

with tab1:
    m = cur.groupby("Month", as_index=False).agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
    m["Margin"] = m["Profit"] / m["Revenue"] * 100
    fig = go.Figure()
    fig.add_bar(x=m["Month"], y=m["Revenue"], name="Revenue (EGP)", marker_color="#6366f1")
    fig.add_scatter(x=m["Month"], y=m["Margin"], name="Profit Margin %", yaxis="y2",
                    mode="lines+markers", line=dict(color="#f59e0b", width=3))
    fig.update_layout(
        title="Monthly Revenue and Profit Margin %", hovermode="x unified",
        yaxis=dict(title="Revenue (EGP)"), yaxis2=dict(title="Margin %", overlaying="y", side="right"),
        legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    comp = cur.groupby(["Branch", "Category"], as_index=False)["Revenue_EGP"].sum()
    fig = px.bar(comp, x="Branch", y="Revenue_EGP", color="Category", barmode="group",
                 title="Revenue by Branch and Category", labels={"Revenue_EGP": "Revenue (EGP)"})
    st.plotly_chart(fig, use_container_width=True)
    ch = cur.groupby(["Month", "Channel"], as_index=False)["Revenue_EGP"].sum()
    fig = px.area(ch, x="Month", y="Revenue_EGP", color="Channel", title="Channel Mix Over Time",
                  labels={"Revenue_EGP": "Revenue (EGP)"})
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    rel = cur.groupby(["Branch", "Category", "Channel"], as_index=False).agg(
        Marketing=("Marketing_Spend_EGP", "sum"), Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
    fig = px.scatter(rel, x="Marketing", y="Revenue", size=rel["Profit"].clip(lower=1), color="Branch",
                     hover_data=["Category", "Channel", "Profit"],
                     title="Marketing Spend vs Revenue (bubble size = Net Profit)",
                     labels={"Marketing": "Marketing Spend (EGP)", "Revenue": "Revenue (EGP)"})
    if len(rel) >= 2:  # simple least-squares trendline (no extra dependency)
        slope, intercept = np.polyfit(rel["Marketing"], rel["Revenue"], 1)
        xs = np.linspace(rel["Marketing"].min(), rel["Marketing"].max(), 50)
        fig.add_scatter(x=xs, y=slope * xs + intercept, mode="lines", name="Trendline",
                        line=dict(color="#94a3b8", dash="dash"))
        st.caption(f"Each extra EGP 1 of marketing is associated with ≈ EGP {slope:,.1f} of revenue (correlation, not causation).")
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    fig = px.sunburst(cur, path=["Branch", "Category", "Channel"], values="Revenue_EGP",
                      title="Click to drill down: Branch → Category → Channel")
    st.plotly_chart(fig, use_container_width=True)
    st.subheader("Raw filtered records (ROLAP drill-through)")
    st.dataframe(cur.drop(columns="Month").sort_values("Date", ascending=False), use_container_width=True, height=300)

# --------------------------------------------------------------- download
st.download_button(
    "⬇️ Download filtered data (CSV)",
    data=cur.drop(columns="Month").to_csv(index=False).encode("utf-8"),
    file_name="filtered_retail_sales.csv",
    mime="text/csv",
)
