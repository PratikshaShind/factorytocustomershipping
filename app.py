import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import pydeck as pdk
from analysis import load_and_clean_data, map_factories, calculate_route_kpis

# 1. Page Configuration
st.set_page_config(page_title="Nassau Candy Logistics Dashboard", layout="wide")
st.title("🍬 Nassau Candy Distributor - Shipping Route Efficiency Dashboard")

# 2. Data Loading Function
@st.cache_data
def get_dashboard_data():
    try:
        df = load_and_clean_data('sample_data.csv')
        df = map_factories(df)
        return df
    except Exception as e:
        # Mock data fallback if file is missing
        np.random.seed(42)
        n = 1000
        states = ['NY', 'CA', 'TX', 'FL', 'IL', 'PA', 'OH', 'GA', 'NC', 'MI']
        products = ["Wonka Bar - Nutty Crunch Surprise", "Laffy Taffy", "Everlasting Gobstopper", "Wonka Bar - Milk Chocolate"]
        modes = ["Standard Shipping", "Expedited Shipping"]
        
        start_dates = pd.to_datetime(np.random.choice(pd.date_range('2026-01-01', '2026-06-01'), n))
        lead_times = np.random.randint(1, 10, n)
        ship_dates = start_dates + pd.to_timedelta(lead_times, unit='D')
        
        df = pd.DataFrame({
            'Row ID': range(1, n+1),
            'Order Date': start_dates,
            'Ship Date': ship_dates,
            'Ship Mode': np.random.choice(modes, n, p=[0.7, 0.3]),
            'State/Province': np.random.choice(states, n),
            'Region': np.random.choice(['East', 'West', 'Central', 'South'], n),
            'Product Name': np.random.choice(products, n),
            'Sales': np.random.uniform(50, 2000, n),
        })
        df = map_factories(df)
        df['Shipping Lead Time'] = (df['Ship Date'] - df['Order Date']).dt.days
        return df

df = get_dashboard_data()

# 3. Sidebar Filters
st.sidebar.header("🕹️ Control Panel / Filters")

min_date = df['Order Date'].min().to_pydatetime()
max_date = df['Order Date'].max().to_pydatetime()
date_range = st.sidebar.date_input("Select Order Date Range:", [min_date, max_date])

if 'Region' in df.columns:
    regions = ['All'] + list(df['Region'].dropna().unique())
    selected_region = st.sidebar.selectbox("Select Region:", regions)
elif 'Country/Region' in df.columns:
    regions = ['All'] + list(df['Country/Region'].dropna().unique())
    selected_region = st.sidebar.selectbox("Select Country/Region:", regions)
    df['Region'] = df['Country/Region']
else:
    selected_region = 'All'
    st.sidebar.info("ℹ️ 'Region' column not found in data.")

if 'State/Province' in df.columns:
    states = ['All'] + list(df['State/Province'].dropna().unique())
    selected_state = st.sidebar.selectbox("Select State:", states)
else:
    selected_state = 'All'

if 'Ship Mode' in df.columns:
    ship_modes = ['All'] + list(df['Ship Mode'].dropna().unique())
    selected_mode = st.sidebar.selectbox("Select Ship Mode:", ship_modes)
else:
    selected_mode = 'All'

delay_threshold = st.sidebar.slider("Delay Threshold (Days):", 1, 14, 5)

# 4. Data Filtering Logic
filtered_df = df.copy()

if len(date_range) == 2:
    start_date, end_date = date_range
    filtered_df = filtered_df[
        (filtered_df['Order Date'].dt.date >= start_date) & 
        (filtered_df['Order Date'].dt.date <= end_date)
    ]

if selected_region != 'All' and 'Region' in filtered_df.columns:
    filtered_df = filtered_df[filtered_df['Region'] == selected_region]

if selected_state != 'All' and 'State/Province' in filtered_df.columns:
    filtered_df = filtered_df[filtered_df['State/Province'] == selected_state]

if selected_mode != 'All' and 'Ship Mode' in filtered_df.columns:
    filtered_df = filtered_df[filtered_df['Ship Mode'] == selected_mode]

route_metrics = calculate_route_kpis(filtered_df, delay_threshold)

# 5. Key Performance Indicators (KPIs)
st.markdown("### 📊 Key Performance Indicators (KPIs)")
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    avg_lt = filtered_df['Shipping Lead Time'].mean() if not filtered_df.empty else 0
    st.metric("Avg Lead Time", f"{avg_lt:.2f} Days")
with kpi2:
    total_orders = filtered_df.shape[0]
    st.metric("Total Shipments", f"{total_orders:,}")
with kpi3:
    delay_pct = (filtered_df['Shipping Lead Time'] > delay_threshold).mean() * 100 if not filtered_df.empty else 0
    st.metric("Delay Frequency (%)", f"{delay_pct:.1f}%", delta=f">{delay_threshold} Days", delta_color="inverse")
with kpi4:
    avg_efficiency = route_metrics['Efficiency_Score'].mean() if not route_metrics.empty else 0
    st.metric("Route Efficiency Score", f"{avg_efficiency:.1f}/100")

st.markdown("---")

# 6. Route Efficiency Leaderboards
st.markdown("### 🏁 Route Efficiency Leaderboard")
col1, col2 = st.columns(2)

with col1:
    st.subheader("🔝 Top 10 Most Efficient Routes (Fastest)")
    if not route_metrics.empty:
        top_10 = route_metrics.sort_values(by='Avg_Lead_Time', ascending=True).head(10)
        fig_top = px.bar(top_10, x='Avg_Lead_Time', y='Route', orientation='h', 
                         color='Avg_Lead_Time', color_continuous_scale='Blues_r',
                         labels={'Avg_Lead_Time': 'Avg Lead Time (Days)'})
        fig_top.update_layout(yaxis={'categoryorder':'total descending'})
        st.plotly_chart(fig_top, use_container_width=True)
    else:
        st.write("No data available.")

with col2:
    st.subheader("⚠️ Bottom 10 Least Efficient Routes (Bottlenecks)")
    if not route_metrics.empty:
        bottom_10 = route_metrics.sort_values(by='Avg_Lead_Time', ascending=False).head(10)
        fig_bottom = px.bar(bottom_10, x='Avg_Lead_Time', y='Route', orientation='h', 
                            color='Avg_Lead_Time', color_continuous_scale='Reds',
                            labels={'Avg_Lead_Time': 'Avg Lead Time (Days)'})
        fig_bottom.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_bottom, use_container_width=True)
    else:
        st.write("No data available.")

st.markdown("---")

# 7. Ship Mode Analysis
st.markdown("### 🚚 Ship Mode Performance Analysis (Cost-Time Tradeoff)")
if not filtered_df.empty:
    fig_box = px.box(filtered_df, x='Ship Mode', y='Shipping Lead Time', color='Ship Mode',
                     labels={'Shipping Lead Time':'Lead Time (Days)'})
    st.plotly_chart(fig_box, use_container_width=True)

st.markdown("---")

# 8. Route Drill-Down
st.markdown("### 🔍 Route Drill-Down Insights")
if not route_metrics.empty:
    selected_drill_route = st.selectbox("Select a Specific Route to Analyze:", route_metrics['Route'].unique())

    if selected_drill_route:
        drill_data = filtered_df[filtered_df['Route'] == selected_drill_route]
        st.write(f"**Timeline & Order Details for:** {selected_drill_route}")
        
        drill_trend = drill_data.groupby('Order Date')['Shipping Lead Time'].mean().reset_index()
        fig_trend = px.line(drill_trend, x='Order Date', y='Shipping Lead Time', 
                            title="Lead Time Trend Over Time",
                            labels={'Shipping Lead Time': 'Avg Lead Time (Days)'})
        st.plotly_chart(fig_trend, use_container_width=True)
        
        st.dataframe(drill_data[['Row ID', 'Order Date', 'Ship Date', 'Ship Mode', 'Product Name', 'Sales', 'Shipping Lead Time']])
else:
    st.write("No routes available for current filter selection.")
