import streamlit as st
import pandas as pd
import plotly.express as px
import os

st.set_page_config(page_title="RIOS Dashboard", layout="wide")
st.title("🥬 RIOS: Retail Inventory Optimization System")
st.markdown("### *Fresh Farm Produce and Perishables - Decision Support Portal*")

csv_filename = "inventory_data.csv"
default_csv_content = """Product_Name,Category,Current_Stock,Reorder_Level,Cost_Price,Selling_Price,Expiry_Days_Left,Historical_Daily_Sales
Spinach,Leafy Greens,45,50,20,35,2,25
Tomatoes,Fruits,120,100,40,60,4,40
Onions,Tubers,300,200,30,50,14,20
Sukuma Wiki,Leafy Greens,30,60,15,25,1,35
Cabbage,Leafy Greens,80,70,50,80,5,15
Carrots,Tubers,150,100,45,70,10,25
Potatoes,Tubers,500,400,25,45,20,50
Mangoes,Fruits,40,60,60,100,3,20
Bananas,Fruits,100,80,30,50,2,30"""

with open(csv_filename, "w") as f:
    f.write(default_csv_content)

df = pd.read_csv(csv_filename)
df.columns = df.columns.str.strip().str.replace(' ', '_').str.title()

st.sidebar.header("🎛️ Manager Control Panel")
price_shift = st.sidebar.slider("Market Price Change (%)", -50, 50, 0)
weather = st.sidebar.selectbox("Weather Forecast", ["Normal", "Heatwave (High Spoilage)", "Heavy Rain (Supply Delay)"])

def apply_logic(row):
    # --- 1. GET THE DATA ---
    curr = row['Current_Stock']
    reorder = row['Reorder_Level']
    expiry = row['Expiry_Days_Left']
    
    # --- 2. CLIMATE INTELLIGENCE (The 'DSS' Brain) ---
    
    # HEAVY RAIN EFFECT: Logistics Risk
    # We increase our 'Safety Buffer' because the truck might be late
    # This directly impacts the Suggested Order volume
    supply_buffer = 1.3 if weather == "Heavy Rain (Supply Delay)" else 1.0

    # HEATWAVE EFFECT: Spoilage Risk
    # We reduce the 'Effective Life' by 2 days because heat kills produce
    effective_life = (expiry - 2) if weather == "Heatwave (High Spoilage)" else expiry

    # --- 3. PROCUREMENT LOGIC (Suggested Order) ---
    # We order if Current Stock is below our 'Safety-Adjusted' Reorder Level
    if curr < (reorder * supply_buffer):
        status = "REORDER"
        # We target a full stock (1.5x reorder) plus the extra rain buffer
        order_qty = round(((reorder * 1.5) - curr) * supply_buffer)
    else:
        status = "STABLE"
        order_qty = 0
        
    # --- 4. PRICING & RISK LOGIC (Pie Chart) ---
    # We use 'effective_life' so the chart changes when it's hot!
    if effective_life <= 2:
        risk = "CRITICAL"
        strategy = "MARKDOWN 30%"
    elif effective_life <= 4:
        risk = "MODERATE"
        strategy = "MONITOR"
    else:
        risk = "SAFE"
        strategy = "RETAIN PRICE"
        
    return pd.Series([status, order_qty, risk, strategy])

df[['Status', 'Suggested_Order', 'Risk_Level', 'Price_Strategy']] = df.apply(apply_logic, axis=1)

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📦 Live Inventory & Procurement Advice")
    st.dataframe(df[['Product_Name', 'Current_Stock', 'Status', 'Suggested_Order', 'Price_Strategy']])

with col2:
    st.subheader("⚠️ Spoilage Risk Analysis")
    
    # 1. We create a 'Summary' that lists all products for each risk level
    # This ensures the hover box shows EVERY item in that slice
    risk_summary = df.groupby('Risk_Level').agg({
        'Current_Stock': 'sum',
        'Product_Name': lambda x: ', '.join(x) # This joins names with commas
    }).reset_index()

    # 2. Build the chart using this summary
    fig = px.pie(risk_summary, 
                 names='Risk_Level', 
                 values='Current_Stock',
                 hover_data=['Product_Name'], # Now includes the full list!
                 color='Risk_Level',
                 color_discrete_map={'CRITICAL':'red', 'MODERATE':'orange', 'SAFE':'green'})
    
    # 3. Make the hover box look professional
    fig.update_traces(
        textinfo='percent+label',
        hovertemplate="<b>%{label}</b><br>Total Stock: %{value}<br>Products: <i>%{customdata[0]}</i>"
    )
    
    st.plotly_chart(fig, width='stretch')

st.divider()
st.subheader("📝 Executive Summary")
total_order = df['Suggested_Order'].sum()
critical_items = len(df[df['Risk_Level'] == 'CRITICAL'])

c1, c2, c3 = st.columns(3)
c1.metric("Total Suggested Order Volume", f"{total_order} Units")
c2.metric("Products at Critical Risk", critical_items)
c3.metric("Current Market Price Index", f"{100 + price_shift}%")

st.info("System Note: Logic is synchronized with the Fresh Farm Produce Strategic Plan.")