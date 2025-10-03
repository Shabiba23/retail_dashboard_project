import streamlit as st
import pandas as pd

st.set_page_config(page_title="Retail Sales Dashboard", layout="wide")

@st.cache_data
def load_data():
    df = pd.read_csv("retail_sales.csv", parse_dates=["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df["weekday"] = df["date"].dt.day_name()
    df["order_value"] = df["revenue"]
    return df

df = load_data()

st.title("🛍️ Retail Sales Dashboard")

st.write("Interactive KPIs, trends, and product insights for a demo retail dataset.")

# Sidebar filters
st.sidebar.header("Filters")
min_date = df["date"].min()
max_date = df["date"].max()
date_range = st.sidebar.date_input("Date range", [min_date, max_date])
if isinstance(date_range, list) and len(date_range) == 2:
    start_date, end_date = date_range
    mask = (df["date"] >= pd.to_datetime(start_date)) & (df["date"] <= pd.to_datetime(end_date))
else:
    mask = pd.Series([True] * len(df))

category_sel = st.sidebar.multiselect("Category", sorted(df["category"].unique().tolist()), [])
if category_sel:
    mask &= df["category"].isin(category_sel)

city_sel = st.sidebar.multiselect("City", sorted(df["city"].unique().tolist()), [])
if city_sel:
    mask &= df["city"].isin(city_sel)

filtered = df[mask].copy()

active_filters = []
if category_sel:
    active_filters.append(f"Category: {', '.join(category_sel)}")
if city_sel:
    active_filters.append(f"City: {', '.join(city_sel)}")
if active_filters:
    st.caption("Active filters — " + " | ".join(active_filters))
else:
    st.caption("No filters applied")


# --- Download filtered data
import io
csv_bytes = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇️ Download filtered CSV",
    data=csv_bytes,
    file_name="filtered_sales.csv",
    mime="text/csv",
)

# --- KPIs
total_revenue = float(filtered["revenue"].sum())
total_orders = int(filtered["order_id"].nunique())
avg_order_value = (
    filtered.groupby("order_id")["revenue"].sum().mean() if total_orders > 0 else 0.0
)

top_product_series = (
    filtered.groupby("product")["revenue"].sum().sort_values(ascending=False).head(1)
)
top_product_name = top_product_series.index[0] if len(top_product_series) else "—"
top_product_value = float(top_product_series.iloc[0]) if len(top_product_series) else 0.0

# Month-over-month change (last complete month vs previous)
monthly = filtered.assign(month=pd.to_datetime(filtered["date"]).dt.to_period("M"))
monthly = monthly.groupby("month", as_index=False)["revenue"].sum()
monthly["month_dt"] = pd.to_datetime(monthly["month"].astype(str))
monthly = monthly.sort_values("month_dt")
mom = 0.0
if len(monthly) >= 2:
    last, prev = monthly.iloc[-1]["revenue"], monthly.iloc[-2]["revenue"]
    if prev != 0:
        mom = (last - prev) / prev * 100

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Revenue", f"£{total_revenue:,.0f}", delta=f"{mom:+.1f}% MoM")
c2.metric("Total Orders", f"{total_orders:,}")
c3.metric("Avg Order Value", f"£{avg_order_value:,.2f}")
c4.metric("Top Product Revenue", f"£{top_product_value:,.0f}")
c5.markdown(f"**Top Product:** {top_product_name}")



# Monthly revenue trend
monthly = filtered.groupby("month", as_index=False)["revenue"].sum()
monthly["month"] = pd.to_datetime(monthly["month"])
monthly = monthly.sort_values("month")

st.subheader("📈 Monthly Revenue Trend")
st.line_chart(monthly.set_index("month")["revenue"])

# Top 10 products
st.subheader("🏆 Top 10 Products by Revenue")
top10 = filtered.groupby("product", as_index=False)["revenue"].sum().sort_values("revenue", ascending=False).head(10)
st.bar_chart(top10.set_index("product")["revenue"])

# Busiest weekdays
st.subheader("📅 Revenue by Weekday")
st.subheader("🏙️ Average Order Value by City")
# AOV per order = sum(order revenue) / number of orders (per city)
city_order_values = (
    filtered.groupby(["city", "order_id"])["revenue"].sum().reset_index()
)
aov_by_city = city_order_values.groupby("city")["revenue"].mean().sort_values(ascending=False)
st.bar_chart(aov_by_city)

weekday_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
weekday_rev = filtered.groupby("weekday", as_index=False)["revenue"].sum()
weekday_rev["weekday"] = pd.Categorical(weekday_rev["weekday"], categories=weekday_order, ordered=True)
weekday_rev = weekday_rev.sort_values("weekday")
st.bar_chart(weekday_rev.set_index("weekday")["revenue"])

st.caption("Tip: Use the sidebar to filter by dates, category, and city.")
