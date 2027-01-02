"""Weather vs Pollution — scatter with OLS regression line, wind/rain filter, and ozone delta."""

from __future__ import annotations

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.db import (
    get_cities,
    get_ozone_hot_vs_cool,
    get_weather_pollution_joined,
    get_wind_rain_corr,
    get_year_bounds,
)
from app.style import apply_plotly_theme, render_footer, render_hero

render_hero(
    "Weather vs Pollution",
    "Test how wind speed, rainfall, and extreme heat drive PM10 dispersion and ozone formation across German cities.",
    eyebrow="CORRELATION LAB · OLS REGRESSION",
)

cities_df = get_cities()
all_cities = cities_df["city_name"].tolist()
min_yr, max_yr = get_year_bounds()

with st.sidebar:
    st.header("Filters")
    selected_cities = st.multiselect("Cities", options=all_cities, default=all_cities[:4])
    year_range = st.slider("Year Range", min_value=max(min_yr, 2022), max_value=max_yr, value=(max(min_yr, 2022), max_yr))
    x_var = st.selectbox(
        "Weather Driver (X-axis)",
        ["wind_max_kmh", "precipitation_mm", "temp_max_c"],
        format_func=lambda v: {
            "wind_max_kmh": "Max Wind Speed (km/h)",
            "precipitation_mm": "Daily Precipitation (mm)",
            "temp_max_c": "Daily Max Temperature (°C)",
        }[v],
    )
    y_var = st.selectbox(
        "Pollutant (Y-axis)",
        ["pm10_mean", "pm25_mean", "no2_mean", "o3_max8h"],
        format_func=lambda v: {
            "pm10_mean": "PM10 Daily Mean (µg/m³)",
            "pm25_mean": "PM2.5 Daily Mean (µg/m³)",
            "no2_mean": "NO₂ Daily Mean (µg/m³)",
            "o3_max8h": "O₃ Max 8h Rolling (µg/m³)",
        }[v],
    )
    rain_filter = st.radio("Rain Filter", ["All days", "Rain days (> 1 mm)", "Dry days (≤ 1 mm)"])

if not selected_cities:
    st.warning("Select at least one city in the sidebar.")
    st.stop()

joined_df = get_weather_pollution_joined(tuple(selected_cities), year_range[0], year_range[1])
if rain_filter == "Rain days (> 1 mm)":
    joined_df = joined_df[joined_df["precipitation_mm"] > 1.0]
elif rain_filter == "Dry days (≤ 1 mm)":
    joined_df = joined_df[joined_df["precipitation_mm"] <= 1.0]

st.subheader("Scatter Plot with Linear Regression Line")
st.markdown(
    '<div class="chart-desc">Shows how daily pollutant levels change with the selected weather driver; the dashed line tracks the overall trend (<b>r</b> = correlation strength, <b>slope</b> = change per unit).</div>',
    unsafe_allow_html=True,
)
plot_df = joined_df[[x_var, y_var, "city_name", "date_key"]].dropna()
if len(plot_df) >= 2:
    fig_sc = px.scatter(
        plot_df,
        x=x_var,
        y=y_var,
        color="city_name",
        opacity=0.55,
        hover_data=["date_key"],
    )
    x_vals = plot_df[x_var].astype(float).to_numpy()
    y_vals = plot_df[y_var].astype(float).to_numpy()
    slope, intercept = np.polyfit(x_vals, y_vals, 1)
    r_val = float(np.corrcoef(x_vals, y_vals)[0, 1])
    xs = np.linspace(x_vals.min(), x_vals.max(), 100)
    fig_sc.add_trace(
        go.Scatter(
            x=xs,
            y=slope * xs + intercept,
            mode="lines",
            name=f"OLS fit (r = {r_val:+.3f}, slope = {slope:+.3f})",
            line=dict(color="#0F1F38", width=3, dash="dash"),
        )
    )
    apply_plotly_theme(fig_sc, height=450, title=f"{y_var.upper()} vs {x_var.replace('_', ' ').title()} with OLS Fit")
    st.plotly_chart(fig_sc, width="stretch")
else:
    st.info("Not enough non-null observations for the current filter selection.")

corr_df = get_wind_rain_corr()
o3_df = get_ozone_hot_vs_cool()

col1, col2 = st.columns(2)
with col1:
    st.subheader("PM10 on Rain Days (>1 mm) vs Dry Days (≤1 mm)")
    st.markdown(
        '<div class="chart-desc">Compares average PM10 on rainy vs dry days across all 16 cities to measure how strongly rainfall washes particles out of the air.</div>',
        unsafe_allow_html=True,
    )
    if not corr_df.empty:
        melted = corr_df.melt(
            id_vars=["city_name", "corr_wind_pm10"],
            value_vars=["pm10_rain_day", "pm10_dry_day"],
            var_name="Condition",
            value_name="Avg PM10 (µg/m³)",
        )
        melted["Condition"] = melted["Condition"].map(
            {"pm10_rain_day": "Rain (>1 mm)", "pm10_dry_day": "Dry (≤1 mm)"}
        )
        fig_rain = px.bar(
            melted,
            x="city_name",
            y="Avg PM10 (µg/m³)",
            color="Condition",
            barmode="group",
            color_discrete_map={"Rain (>1 mm)": "#0284C7", "Dry (≤1 mm)": "#D97706"},
        )
        apply_plotly_theme(fig_rain, height=390, title="PM10 on Rain Days (>1 mm) vs Dry Days (≤1 mm)")
        st.plotly_chart(fig_rain, width="stretch")
        st.dataframe(corr_df, width="stretch", hide_index=True)

with col2:
    st.subheader("Ozone on Hot Days (≥30 °C) vs Cool Days (<25 °C)")
    st.markdown(
        '<div class="chart-desc">Compares peak 8-hour rolling ozone (O₃) on hot vs cooler days across all 16 cities to show how heat accelerates ozone buildup.</div>',
        unsafe_allow_html=True,
    )
    if not o3_df.empty:
        melted_o3 = o3_df.melt(
            id_vars=["city_name"],
            value_vars=["o3_hot_ge30", "o3_cool_lt25"],
            var_name="Day Type",
            value_name="Avg O₃ Max 8h (µg/m³)",
        )
        melted_o3["Day Type"] = melted_o3["Day Type"].map(
            {"o3_hot_ge30": "Hot (≥30 °C)", "o3_cool_lt25": "Cool (<25 °C)"}
        )
        fig_o3 = px.bar(
            melted_o3,
            x="city_name",
            y="Avg O₃ Max 8h (µg/m³)",
            color="Day Type",
            barmode="group",
            color_discrete_map={"Hot (≥30 °C)": "#DC2626", "Cool (<25 °C)": "#0F766E"},
        )
        apply_plotly_theme(fig_o3, height=390, title="Ozone on Hot Days (≥30 °C) vs Cool Days (<25 °C)")
        st.plotly_chart(fig_o3, width="stretch")
        st.dataframe(o3_df, width="stretch", hide_index=True)

render_footer()
