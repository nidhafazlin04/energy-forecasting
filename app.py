import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Campus Energy Dashboard", layout="wide")
st.title("Campus Energy Dashboard")

df = pd.read_csv("energy_dummy_data.csv", parse_dates=["timestamp"])

# Sidebar
building = st.sidebar.selectbox("Building", df.building.unique())
d = df[df.building == building].sort_values("timestamp")
limit = st.sidebar.number_input("Peak limit (kWh per hour)",
                                value=float(round(d.actual_kwh.quantile(0.9))),
                                key=f"limit_{building}")
tariff = st.sidebar.number_input("Tariff (₹ per kWh, assumed)", value=8.0)
temp = st.sidebar.slider("AC setpoint (°C)", 20, 28, 22)

# Next 24 hours = first 24 rows without actual readings
future = d[d.actual_kwh.isna()].head(24)
total = future.forecast_kwh.sum()
peak = future.loc[future.forecast_kwh.idxmax()]

# Top cards
c1, c2, c3, c4 = st.columns(4)
c1.metric("Next 24 h forecast", f"{total:,.0f} kWh")
c2.metric("Peak hour", peak.timestamp.strftime("%d %b, %H:%M"))
c3.metric("Monthly bill (estimate)", f"₹{total * 30 * tariff:,.0f}")
c4.metric("CO₂, next 24 h", f"{total * 0.7:,.0f} kg")

# Main chart
fig = px.line(d, x="timestamp", y=["actual_kwh", "forecast_kwh"])
fig.add_hline(y=limit, line_dash="dash", annotation_text="Peak limit")
st.plotly_chart(fig)

# Alerts
high = future[future.forecast_kwh > limit]
if len(high):
    st.warning(f"{len(high)} hour(s) in the next 24 above the limit. "
               f"First: {high.timestamp.iloc[0]:%d %b, %H:%M}")
else:
    st.success("No peak expected in the next 24 hours")

unusual = d[d.actual_kwh > d.forecast_kwh * 1.2]
if len(unusual):
    st.error(f"{len(unusual)} hour(s) of unusual usage (over 20% above forecast)")
    st.dataframe(unusual, hide_index=True)

# What-if: assumes AC is 40% of load, 6% of AC energy saved per degree above 22°C
saved = total * 0.4 * 0.06 * (temp - 22)
st.subheader("What-if: AC setpoint (estimate, next 24 h)")
a, b, c = st.columns(3)
a.metric("Energy saved", f"{saved:,.0f} kWh")
b.metric("Money saved", f"₹{saved * tariff:,.0f}")
c.metric("CO₂ avoided", f"{saved * 0.7:,.0f} kg")

# Compare buildings
st.subheader("Forecast by building, next 24 h")
all_next = df[df.actual_kwh.isna()].sort_values("timestamp").groupby("building").head(24)
st.bar_chart(all_next.groupby("building").forecast_kwh.sum())

st.subheader("Saving tips")
st.markdown("- Raise AC setpoint to 24°C\n- Move heavy loads away from peak hours\n"
            "- Switch off lights and equipment in empty rooms")
