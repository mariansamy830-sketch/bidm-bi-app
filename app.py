from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="US Superstore BI Dashboard", page_icon="📊", layout="wide")

SHIP_DAYS_TARGET = 4.0  # business target: average delivery time in days


# ---------------------------------------------------------------- Data
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(
        Path(__file__).parent / "data" / "superstore_sales.csv",
        parse_dates=["Order Date", "Ship Date"],
    )
    df["Ship_Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["YearMonth"] = df["Order Date"].dt.to_period("M").astype(str)
    return df


df = load_data()

# ---------------------------------------------------------------- Sidebar filters (OLAP slice & dice)
st.sidebar.header("🔎 Filters")
min_d, max_d = df["Order Date"].min().date(), df["Order Date"].max().date()
default_start = max(min_d, pd.Timestamp(year=max_d.year, month=1, day=1).date())  # latest calendar year
date_range = st.sidebar.date_input(
    "Order date range", (default_start, max_d), min_value=min_d, max_value=max_d
)
regions = st.sidebar.multiselect("Region", sorted(df["Region"].unique()), default=sorted(df["Region"].unique()))
categories = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
segments = st.sidebar.multiselect("Customer segment", sorted(df["Segment"].unique()), default=sorted(df["Segment"].unique()))
ship_modes = st.sidebar.multiselect("Ship mode", sorted(df["Ship Mode"].unique()), default=sorted(df["Ship Mode"].unique()))

if not (isinstance(date_range, tuple) and len(date_range) == 2):
    st.info("Select both a start and an end date.")
    st.stop()

start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])


def apply_filters(d: pd.DataFrame, s: pd.Timestamp, e: pd.Timestamp) -> pd.DataFrame:
    return d[
        d["Order Date"].between(s, e)
        & d["Region"].isin(regions)
        & d["Category"].isin(categories)
        & d["Segment"].isin(segments)
        & d["Ship Mode"].isin(ship_modes)
    ]


filtered = apply_filters(df, start, end)

if filtered.empty:
    st.warning("No data matches the current filters. Please widen your selection.")
    st.stop()

# Previous period of equal length (for KPI deltas)
span = end - start
prev = apply_filters(df, start - span - pd.Timedelta(days=1), start - pd.Timedelta(days=1))


def kpis(d: pd.DataFrame):
    sales = d["Sales"].sum()
    orders = d["Order ID"].nunique()
    return sales, orders, (sales / orders if orders else 0.0), d["Ship_Days"].mean()


sales, orders, aov, ship_days = kpis(filtered)
has_prev = not prev.empty
p_sales, p_orders, p_aov, p_ship = kpis(prev) if has_prev else (None, None, None, None)


def pct(cur, old):
    return f"{(cur - old) / old * 100:+.1f}% vs prev. period" if old else None


# ---------------------------------------------------------------- Header + KPIs
st.title("📊 US Superstore — Executive BI Dashboard")
st.caption(f"{start.date()} → {end.date()} • {len(filtered):,} order lines • Source: Kaggle “Sales Forecasting” (Superstore) dataset")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Sales", f"${sales / 1e3:,.1f}K", pct(sales, p_sales) if has_prev else None)
k2.metric("Orders", f"{orders:,}", pct(orders, p_orders) if has_prev else None)
k3.metric("Avg Order Value", f"${aov:,.0f}", pct(aov, p_aov) if has_prev else None)
k4.metric(
    "Avg Delivery Time",
    f"{ship_days:.1f} days",
    f"{ship_days - p_ship:+.2f} days vs prev." if has_prev else f"Target ≤ {SHIP_DAYS_TARGET:.0f} days",
    delta_color="inverse",
)

# ---------------------------------------------------------------- Automated insights
region_sales = filtered.groupby("Region")["Sales"].sum()
top_region = region_sales.idxmax()
st.success(
    f"🏆 **{top_region}** is the top region with ${region_sales.max() / 1e3:,.1f}K "
    f"({region_sales.max() / sales * 100:.1f}% of sales)."
)

alerts = []
if ship_days > SHIP_DAYS_TARGET:
    alerts.append(f"average delivery time is {ship_days:.1f} days (target ≤ {SHIP_DAYS_TARGET:.0f})")
if has_prev and p_sales and sales < p_sales:
    alerts.append(f"sales are down {abs(sales - p_sales) / p_sales * 100:.1f}% vs the previous period")
if has_prev:
    cur_c = filtered.groupby("Category")["Sales"].sum()
    old_c = prev.groupby("Category")["Sales"].sum()
    chg = ((cur_c - old_c) / old_c).dropna()
    if not chg.empty and chg.min() < 0:
        alerts.append(f"**{chg.idxmin()}** fell {abs(chg.min()) * 100:.1f}% vs the previous period")
if alerts:
    st.warning("⚠️ **Action needed:** " + "; ".join(alerts) + ".")
else:
    st.info("✅ Delivery time and sales are on target for the selected filters.")

# ---------------------------------------------------------------- Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📈 Trend", "📊 Comparison", "🎯 Relationship & Drill-Down", "🧾 Scorecard & Export"])

with tab1:
    monthly = filtered.groupby("YearMonth", as_index=False).agg(
        Sales=("Sales", "sum"), Orders=("Order ID", "nunique")
    )
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Sales"], name="Sales ($)", marker_color="#3B82F6"), secondary_y=False)
    fig.add_trace(
        go.Scatter(x=monthly["YearMonth"], y=monthly["Orders"], name="Orders", mode="lines+markers", line=dict(color="#10B981", width=3)),
        secondary_y=True,
    )
    fig.update_layout(title="Monthly Sales vs Number of Orders", hovermode="x unified", template="plotly_dark")
    fig.update_yaxes(title_text="Sales ($)", secondary_y=False)
    fig.update_yaxes(title_text="Orders", secondary_y=True, rangemode="tozero")
    st.plotly_chart(fig, width="stretch")

with tab2:
    sub = (
        filtered.groupby(["Sub-Category", "Category"], as_index=False)
        .agg(Sales=("Sales", "sum"), Orders=("Order ID", "nunique"))
        .sort_values("Sales")
    )
    fig = px.bar(
        sub, x="Sales", y="Sub-Category", orientation="h", color="Category",
        text_auto=".3s", template="plotly_dark", title="Sales by Sub-Category (ranked)",
    )
    fig.update_layout(height=520)
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        fig = px.pie(filtered, names="Region", values="Sales", hole=0.5, template="plotly_dark", title="Sales Share by Region")
        st.plotly_chart(fig, width="stretch")
    with c2:
        order_days = filtered.groupby(["Order ID", "Ship Mode"], as_index=False)["Ship_Days"].mean()
        fig = px.box(order_days, x="Ship Mode", y="Ship_Days", color="Ship Mode", template="plotly_dark", title="Delivery Days by Ship Mode")
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, width="stretch")

with tab3:
    st.subheader("Do bigger markets order more? (State level)")
    states = filtered.groupby(["State", "Region"], as_index=False).agg(
        Sales=("Sales", "sum"), Orders=("Order ID", "nunique"), Customers=("Customer ID", "nunique")
    )
    try:
        fig = px.scatter(
            states, x="Orders", y="Sales", size="Customers", color="Region", hover_name="State",
            trendline="ols" if len(states) > 2 else None, template="plotly_dark",
            title="Orders vs Sales per State (bubble = customers)",
        )
    except Exception:  # statsmodels missing -> draw without the trendline
        fig = px.scatter(
            states, x="Orders", y="Sales", size="Customers", color="Region", hover_name="State",
            template="plotly_dark", title="Orders vs Sales per State (bubble = customers)",
        )
    st.plotly_chart(fig, width="stretch")

    st.subheader("Drill-Down: Region → Category → Sub-Category")
    fig = px.sunburst(filtered, path=["Region", "Category", "Sub-Category"], values="Sales", template="plotly_dark")
    st.plotly_chart(fig, width="stretch")

with tab4:
    sc = filtered.groupby("Region").agg(
        Sales=("Sales", "sum"), Orders=("Order ID", "nunique"), Ship_Days=("Ship_Days", "mean")
    )
    sc["AOV"] = sc["Sales"] / sc["Orders"]
    sc["Sales_K"] = sc["Sales"] / 1e3
    trend = (
        filtered.groupby(["Region", "YearMonth"])["Sales"].sum()
        .groupby("Region").apply(lambda s: (s.tail(6) / 1e3).round(2).tolist())
    )
    sc["Trend"] = trend
    sc = sc.reset_index().sort_values("Sales_K", ascending=False)
    st.dataframe(
        sc[["Region", "Sales_K", "Orders", "AOV", "Ship_Days", "Trend"]],
        width="stretch",
        hide_index=True,
        column_config={
            "Sales_K": st.column_config.ProgressColumn(
                "Sales ($K)", format="%.0f", min_value=0, max_value=float(sc["Sales_K"].max())
            ),
            "Orders": st.column_config.NumberColumn("Orders", format="%d"),
            "AOV": st.column_config.NumberColumn("Avg Order ($)", format="$%.0f"),
            "Ship_Days": st.column_config.NumberColumn("Avg Delivery (days)", format="%.1f"),
            "Trend": st.column_config.LineChartColumn("6-Mo Sales Trend"),
        },
    )
    st.download_button(
        "⬇️ Download filtered data (CSV)",
        filtered.drop(columns=["YearMonth"]).to_csv(index=False).encode("utf-8"),
        file_name="filtered_superstore_sales.csv",
        mime="text/csv",
    )
