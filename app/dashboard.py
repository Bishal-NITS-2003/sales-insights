# dashboard.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from prophet import Prophet
import datetime

st.set_page_config(layout="wide", page_title="Sales Insights")

st.title('📊 Sales Insights — A Business Analysis Project')

# ----------------------------
# Load processed CSVs
# ----------------------------
@st.cache_data
def load_data():
    orders = pd.read_csv('data/orders_processed.csv', parse_dates=['order_timestamp'])
    top_skus = pd.read_csv('data/top_skus.csv')
    weekly_gmv = pd.read_csv('data/weekly_gmv.csv', parse_dates=['week'])
    seller_perf = pd.read_csv('data/seller_perf.csv')
    return orders, top_skus, weekly_gmv, seller_perf

orders, top_skus, weekly_gmv, seller_perf = load_data()
orders['gmv'] = orders['price'] * orders['quantity']

# ----------------------------
# Sidebar Filters (Interactive)
# ----------------------------
st.sidebar.header("🔍 Filters")

# Date range filter
min_date = orders['order_timestamp'].min().date()
max_date = orders['order_timestamp'].max().date()
date_range = st.sidebar.date_input("Select Date Range", [min_date, max_date])

# Category filter
categories = ['All'] + sorted(orders['category'].unique().tolist())
selected_category = st.sidebar.selectbox("Select Category", categories)

# Apply filters
filtered_orders = orders.copy()
filtered_orders = filtered_orders[
    (filtered_orders['order_timestamp'].dt.date >= date_range[0]) &
    (filtered_orders['order_timestamp'].dt.date <= date_range[1])
]

if selected_category != 'All':
    filtered_orders = filtered_orders[filtered_orders['category'] == selected_category]

# ✅ Add download button here
csv_data = filtered_orders.to_csv(index=False)
st.sidebar.download_button(
    label="⬇️ Download Filtered Data (CSV)",
    data=csv_data,
    file_name="filtered_orders.csv",
    mime="text/csv"
)
# ----------------------------
# Key Metrics
# ----------------------------
total_gmv = filtered_orders['gmv'].sum()
total_orders = filtered_orders['order_id'].nunique()
total_users = filtered_orders['user_id'].nunique()
avg_order_value = total_gmv / total_orders if total_orders else 0
total_returns = filtered_orders['is_returned'].sum()
return_rate = (total_returns / total_orders) * 100 if total_orders else 0

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric('Total GMV', f"₹{total_gmv:,.0f}")
col2.metric('Total Orders', f"{total_orders}")
col3.metric('Unique Users', f"{total_users}")
col4.metric('Avg Order Value', f"₹{avg_order_value:,.0f}")
col5.metric('Return Rate', f"{return_rate:.2f}%")

st.markdown("---")

# ----------------------------
# Weekly GMV Trend
# ----------------------------
st.subheader('📈 Weekly GMV Trend')
weekly_filtered = filtered_orders.copy()
weekly_filtered['week'] = weekly_filtered['order_timestamp'].dt.to_period('W').apply(lambda r: r.start_time)
weekly_gmv_filtered = weekly_filtered.groupby('week')['gmv'].sum().reset_index()

st.line_chart(weekly_gmv_filtered.set_index('week')['gmv'])

# ----------------------------
# Forecasting Section
# ----------------------------
st.subheader('🔮 GMV Forecast (Next 4 Weeks)')
df = weekly_gmv.rename(columns={'week': 'ds', 'gmv': 'y'})
model = Prophet()
model.fit(df)
future = model.make_future_dataframe(periods=4, freq='W')
forecast = model.predict(future)
st.line_chart(forecast.set_index('ds')[['yhat', 'yhat_lower', 'yhat_upper']])

# ----------------------------
# Returns Deep Dive Chart
# ----------------------------
st.subheader('♻️ Returns Deep Dive by Category')
return_rate_cat = filtered_orders.groupby('category')['is_returned'].mean().reset_index()

fig, ax = plt.subplots(figsize=(8,4))
sns.barplot(data=return_rate_cat.sort_values('is_returned', ascending=False),
            x='category', y='is_returned', palette='coolwarm', ax=ax)
ax.set_ylabel('Return Rate')
ax.set_xlabel('Category')
plt.xticks(rotation=45)
st.pyplot(fig)

# ----------------------------
# Seller Performance
# ----------------------------
st.subheader('🏪 Seller GMV vs Return Rate')
fig2, ax2 = plt.subplots(figsize=(8,4))
sns.scatterplot(data=seller_perf, x='gmv', y='return_rate', s=60, ax=ax2)
ax2.set_xlabel('GMV')
ax2.set_ylabel('Return Rate')
st.pyplot(fig2)

# ----------------------------
# Top SKUs
# ----------------------------
st.subheader('🏆 Top 20 SKUs by GMV')
st.dataframe(top_skus.sort_values('gmv', ascending=False).head(20))

st.markdown("---")

# ----------------------------
# Key Insights Summary (Automatic)
# ----------------------------
st.subheader('💡 Key Insights Summary')

latest_gmv = weekly_gmv_filtered['gmv'].iloc[-1] if len(weekly_gmv_filtered) else 0
prev_gmv = weekly_gmv_filtered['gmv'].iloc[-2] if len(weekly_gmv_filtered) > 1 else 0
gmv_change = ((latest_gmv - prev_gmv) / prev_gmv * 100) if prev_gmv else 0

insights = []

if gmv_change > 0:
    insights.append(f"GMV grew by **{gmv_change:.1f}%** in the last week.")
else:
    insights.append(f"GMV declined by **{abs(gmv_change):.1f}%** in the last week.")

if return_rate > 10:
    insights.append(f"Return rate is relatively high (**{return_rate:.1f}%**), suggesting potential product quality or expectation issues.")
else:
    insights.append(f"Return rate is under control at **{return_rate:.1f}%**, indicating healthy post-purchase satisfaction.")

top_category = filtered_orders.groupby('category')['gmv'].sum().idxmax()
insights.append(f"Top-performing category: **{top_category}** with maximum GMV contribution.")

st.write("\n\n".join(f"- {i}" for i in insights))

st.caption("A sample project on Sales Insights built — by Bishal Das")
