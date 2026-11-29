from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Global Electronics Retail BI", page_icon="📊", layout="wide")

TEMPLATE = "plotly_dark"
DROP_ALERT = -15.0     # % revenue decline vs previous period that triggers an alert
SLOW_DELIVERY = 5.0    # average online delivery days considered slow


# ---------------------------------------------------------------- data
@st.cache_data
def load_data() -> pd.DataFrame:
    """Reads the raw Maven tables from data/ and joins them into one analysis table."""
    folder = Path(__file__).parent / "data"          # relative path = cloud-safe
    sales = pd.read_csv(folder / "Sales.csv", encoding="latin1", parse_dates=["Order Date", "Delivery Date"])
    products = pd.read_csv(folder / "Products.csv", encoding="latin1")
    stores = pd.read_csv(folder / "Stores.csv", encoding="latin1")
    customers = pd.read_csv(folder / "Customers.csv", encoding="latin1")

    for col in ["Unit Cost USD", "Unit Price USD"]:
        products[col] = products[col].astype(str).str.replace(r"[\$,\s]", "", regex=True).astype(float)

    m = (sales
         .merge(products, on="ProductKey", how="left")
         .merge(stores[["StoreKey", "Country"]].rename(columns={"Country": "Store_Country"}), on="StoreKey", how="left")
         .merge(customers[["CustomerKey", "Country", "Continent"]]
                .rename(columns={"Country": "Customer_Country", "Continent": "Customer_Continent"}),
                on="CustomerKey", how="left"))

    df = pd.DataFrame({
        "Order_Number": m["Order Number"],
        "Date": m["Order Date"],
        "Delivery_Days": (m["Delivery Date"] - m["Order Date"]).dt.days,
        "Channel": np.where(m["Store_Country"].eq("Online"), "Online", "In-Store"),
        "Store_Country": m["Store_Country"],
        "Customer_Continent": m["Customer_Continent"],
        "Customer_Country": m["Customer_Country"],
        "Category": m["Category"],
        "Subcategory": m["Subcategory"],
        "Brand": m["Brand"],
        "Product": m["Product Name"],
        "Unit_Price_USD": m["Unit Price USD"],
        "Quantity": m["Quantity"],
        "Revenue_USD": (m["Quantity"] * m["Unit Price USD"]).round(2),
        "Profit_USD": (m["Quantity"] * (m["Unit Price USD"] - m["Unit Cost USD"])).round(2),
    })
    df["YearMonth"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    return df


def kpis(d: pd.DataFrame) -> dict:
    rev, prof = d["Revenue_USD"].sum(), d["Profit_USD"].sum()
    orders = d["Order_Number"].nunique()
    return {"rev": rev, "prof": prof, "margin": prof / rev * 100 if rev else 0.0,
            "orders": orders, "aov": rev / orders if orders else 0.0}


def pct(now: float, before: float):
    return None if before == 0 else f"{(now - before) / before * 100:+.1f}% vs prev. period"


df = load_data()

# ------------------------------------------------------------- sidebar
st.sidebar.header("🎛️ Filters")
min_d, max_d = df["Date"].min().date(), df["Date"].max().date()
default_start = max(min_d, (pd.Timestamp(max_d) - pd.Timedelta(days=364)).date())   # last 12 months
date_range = st.sidebar.date_input("Order date range", (default_start, max_d), min_value=min_d, max_value=max_d)
countries = st.sidebar.multiselect("Store country", sorted(df["Store_Country"].unique()),
                                   default=sorted(df["Store_Country"].unique()))
categories = st.sidebar.multiselect("Product category", sorted(df["Category"].unique()),
                                    default=sorted(df["Category"].unique()))
continents = st.sidebar.multiselect("Customer continent", sorted(df["Customer_Continent"].unique()),
                                    default=sorted(df["Customer_Continent"].unique()))

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Pick both a start and an end date to continue.")
    st.stop()
start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])

base = df[df["Store_Country"].isin(countries) & df["Category"].isin(categories)
          & df["Customer_Continent"].isin(continents)]
filtered = base[(base["Date"] >= start) & (base["Date"] <= end)]

# Empty-filter guard: never show a traceback
if filtered.empty:
    st.warning("No data matches these filters. Widen the date range or select more countries, categories or continents.")
    st.stop()

# previous period of equal length (for deltas)
span = end - start + pd.Timedelta(days=1)
previous = base[(base["Date"] >= start - span) & (base["Date"] < start)]
has_prev = not previous.empty
cur, prev = kpis(filtered), kpis(previous)

# --------------------------------------------------------------- header
st.title("📊 Global Electronics Retailer — Executive BI Dashboard")
st.caption(f"{start:%d %b %Y} → {end:%d %b %Y}  •  {len(filtered):,} order lines  •  "
           "Deltas compare with the previous period of equal length. Use the sidebar to slice and dice.")

# ------------------------------------------------------------ KPI cards
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue", f"${cur['rev'] / 1e6:.2f}M", pct(cur["rev"], prev["rev"]) if has_prev else None)
c2.metric("Profit", f"${cur['prof'] / 1e6:.2f}M", pct(cur["prof"], prev["prof"]) if has_prev else None)
c3.metric("Profit Margin", f"{cur['margin']:.1f}%",
          f"{cur['margin'] - prev['margin']:+.1f} pts vs prev. period" if has_prev else None)
c4.metric("Orders", f"{cur['orders']:,}", pct(cur["orders"], prev["orders"]) if has_prev else None)
c5.metric("Avg Order Value", f"${cur['aov']:,.0f}", pct(cur["aov"], prev["aov"]) if has_prev else None)

# ---------------------------------------------------- automated insights
st.subheader("💡 Automated Insights")
by_country = filtered.groupby("Store_Country").agg(Revenue=("Revenue_USD", "sum"), Profit=("Profit_USD", "sum"),
                                                   Orders=("Order_Number", "nunique"))
by_country["Margin"] = by_country["Profit"] / by_country["Revenue"] * 100
by_country["AOV"] = by_country["Revenue"] / by_country["Orders"]
top_c = by_country["Revenue"].idxmax()
cat_rev = filtered.groupby("Category")["Revenue_USD"].sum()
top_cat = cat_rev.idxmax()
st.success(f"🏆 **Top market:** {top_c} generates ${by_country.loc[top_c, 'Revenue'] / 1e6:.2f}M "
           f"({by_country.loc[top_c, 'Revenue'] / by_country['Revenue'].sum() * 100:.1f}% of revenue). "
           f"**Top category:** {top_cat} ({cat_rev[top_cat] / cat_rev.sum() * 100:.1f}%).")

if has_prev:
    chg = (filtered.groupby("Category")["Revenue_USD"].sum().to_frame("now")
           .join(previous.groupby("Category")["Revenue_USD"].sum().to_frame("before"), how="left").fillna(0))
    chg = chg[chg["before"] > 0]
    chg["pct"] = (chg["now"] - chg["before"]) / chg["before"] * 100
    bad = chg[chg["pct"] < DROP_ALERT].sort_values("pct").head(3)
    if bad.empty:
        st.success("✅ No category lost more than 15% of revenue versus the previous period.")
    for cat_name, r in bad.iterrows():
        st.warning(f"⚠️ **Action needed:** {cat_name} revenue is {r['pct']:.1f}% vs the previous period. "
                   "Review pricing, stock and promotions for this category.")

online = filtered[filtered["Channel"] == "Online"]
if not online.empty:
    avg_del = online["Delivery_Days"].mean()
    if avg_del > SLOW_DELIVERY:
        st.warning(f"⚠️ Online delivery is slow: average {avg_del:.1f} days (target ≤ {SLOW_DELIVERY:.0f}).")
    else:
        st.info(f"🚚 Online delivery averages {avg_del:.1f} days, within the {SLOW_DELIVERY:.0f}-day target.")

st.divider()

# ----------------------------------------------------------------- tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📈 Trend", "📊 Categories & Channels", "🎯 Price vs Volume",
                                         "🔎 Drill-down", "🏆 Scorecard & Data"])

with tab1:
    st.markdown("**How are revenue and profitability evolving?** Revenue (bars) vs profit margin % (line).")
    monthly = filtered.groupby("YearMonth").agg(Revenue=("Revenue_USD", "sum"), Profit=("Profit_USD", "sum")).reset_index()
    monthly["Margin_Pct"] = monthly["Profit"] / monthly["Revenue"] * 100
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Revenue"], name="Revenue (USD)", marker_color="#3B82F6"),
                  secondary_y=False)
    fig.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Margin_Pct"], name="Margin %", mode="lines+markers",
                             line=dict(color="#10B981", width=3)), secondary_y=True)
    fig.update_yaxes(title_text="Revenue (USD)", secondary_y=False)
    fig.update_yaxes(title_text="Margin %", secondary_y=True)
    fig.update_layout(hovermode="x unified", template=TEMPLATE, legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.markdown("**Which categories drive revenue?** Bar length = revenue, color = margin %.")
    cat = filtered.groupby("Category", as_index=False).agg(Revenue=("Revenue_USD", "sum"), Profit=("Profit_USD", "sum"))
    cat["Margin"] = cat["Profit"] / cat["Revenue"] * 100
    cat = cat.sort_values("Revenue")
    fig = px.bar(cat, x="Revenue", y="Category", orientation="h", color="Margin",
                 color_continuous_scale="Tealgrn", text_auto=".3s", template=TEMPLATE)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Channel mix (Online vs In-Store)**")
    ch = filtered.groupby("Channel", as_index=False)["Revenue_USD"].sum()
    fig = px.pie(ch, names="Channel", values="Revenue_USD", hole=0.5, template=TEMPLATE)
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.markdown("**Do cheaper products sell more units?** Each bubble = one product; bubble size = profit. "
                "Log scales, with a log-log OLS trend line.")
    sc = filtered.groupby(["Product", "Category"], as_index=False).agg(
        Price=("Unit_Price_USD", "mean"), Units=("Quantity", "sum"), Profit=("Profit_USD", "sum"))
    sc["Profit"] = sc["Profit"].clip(lower=1)
    fig = px.scatter(sc, x="Price", y="Units", size="Profit", color="Category", hover_name="Product",
                     log_x=True, log_y=True, template=TEMPLATE,
                     labels={"Price": "Unit price (USD)", "Units": "Units sold"})
    if len(sc) >= 3 and sc["Price"].nunique() > 1:
        lx, ly = np.log10(sc["Price"]), np.log10(sc["Units"])
        slope, intercept = np.polyfit(lx, ly, 1)
        r2 = np.corrcoef(lx, ly)[0, 1] ** 2
        xs = np.linspace(lx.min(), lx.max(), 50)
        fig.add_trace(go.Scatter(x=10 ** xs, y=10 ** (slope * xs + intercept), mode="lines",
                                 name=f"OLS trend (R² = {r2:.2f})", line=dict(color="white", dash="dash")))
        st.plotly_chart(fig, use_container_width=True)
        if r2 < 0.1:
            st.info(f"Price explains very little of the volume differences between products (R² = {r2:.2f}), "
                    "so unit price alone is not what drives sales here.")
        else:
            st.info(f"A 10% higher price is associated with about {abs(slope) * 10:.1f}% "
                    f"{'fewer' if slope < 0 else 'more'} units sold (R² = {r2:.2f}).")
    else:
        st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.markdown("**Drill down:** click a slice to go Store country → Category → Subcategory.")
    sb = filtered.groupby(["Store_Country", "Category", "Subcategory"], as_index=False)["Revenue_USD"].sum()
    fig = px.sunburst(sb, path=["Store_Country", "Category", "Subcategory"], values="Revenue_USD", template=TEMPLATE)
    fig.update_layout(height=600)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Delivery performance:** online delivery time (days) by customer continent.")
    if online.empty:
        st.info("No online orders in the current selection.")
    else:
        st.plotly_chart(px.box(online, x="Customer_Continent", y="Delivery_Days", color="Customer_Continent",
                               template=TEMPLATE), use_container_width=True)

with tab5:
    st.markdown("**Store-country scorecard** with progress bars and 6-month revenue sparklines.")
    last6 = sorted(filtered["YearMonth"].unique())[-6:]
    trend = (filtered[filtered["YearMonth"].isin(last6)].groupby(["Store_Country", "YearMonth"])["Revenue_USD"].sum()
             .unstack(fill_value=0).reindex(columns=last6, fill_value=0))
    tbl = by_country.reset_index()
    tbl["Revenue"] = tbl["Revenue"] / 1e6
    tbl["Trend"] = tbl["Store_Country"].map(
        lambda b: (trend.loc[b] / 1e6).round(3).tolist() if b in trend.index else [])
    st.dataframe(
        tbl[["Store_Country", "Revenue", "Margin", "AOV", "Trend"]].sort_values("Revenue", ascending=False),
        use_container_width=True, hide_index=True,
        column_config={
            "Store_Country": "Store country",
            "Revenue": st.column_config.ProgressColumn("Revenue (USD M)", format="%.2f", min_value=0,
                                                       max_value=float(max(tbl["Revenue"].max(), 0.01))),
            "Margin": st.column_config.NumberColumn("Margin %", format="%.1f%%"),
            "AOV": st.column_config.NumberColumn("Avg order value", format="$%.0f"),
            "Trend": st.column_config.LineChartColumn("6-month trend"),
        },
    )

    st.markdown("**Filtered data** (first 500 rows)")
    show = filtered.drop(columns=["YearMonth"])
    st.dataframe(show.head(500), use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download filtered data (CSV)", show.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_retail_sales.csv", mime="text/csv")
