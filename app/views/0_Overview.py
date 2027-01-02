"""Overview page — executive telemetry KPIs, Germany map, and hottest days."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from app.db import (
    get_cities,
    get_city_map_summary,
    get_hot_days_per_summer,
    get_hottest_days,
    get_overview_kpis,
    get_year_bounds,
)
from app.style import apply_plotly_theme, render_footer, render_hero, render_kpi

render_hero(
    "Climate & Air Quality Germany",
    "Heatwaves, warming trends, and air pollution across all 16 federal state capitals · 2015–2025 · Powered strictly by PostgreSQL & Open-Meteo",
    eyebrow="EXECUTIVE OVERVIEW · 16 STATE CAPITALS",
)

try:
    cities_df = get_cities()
    min_yr, max_yr = get_year_bounds()
except Exception as exc:
    st.error(
        f"Unable to connect to PostgreSQL. Verify `DATABASE_URL` in `.env` and ensure the pipeline has run.\n\n`{exc}`"
    )
    render_footer()
    st.stop()

all_city_names = cities_df["city_name"].tolist()

with st.sidebar:
    st.markdown("### **Filters**")
    selected_cities = st.multiselect(
        "Cities",
        options=all_city_names,
        default=all_city_names,
        help="Filter KPIs, map, and charts across the 16 state capitals.",
    )
    year_range = st.slider("Year Range", min_value=min_yr, max_value=max_yr, value=(min_yr, max_yr))

if not selected_cities:
    st.warning("Select at least one city in the sidebar.")
    st.stop()

cities_tuple = tuple(selected_cities)
start_yr, end_yr = year_range

kpis = get_overview_kpis(cities_tuple, start_yr, end_yr)
map_df = get_city_map_summary(cities_tuple, start_yr, end_yr)
summer_df = get_hot_days_per_summer(cities_tuple, start_yr, end_yr)
hottest_df = get_hottest_days(cities_tuple, start_yr, end_yr, limit=20)

c1, c2, c3, c4 = st.columns(4)
with c1:
    if kpis["hottest"]:
        render_kpi(
            "Hottest Day Recorded",
            f"{kpis['hottest']['temp_max_c']:.1f} °C",
            f"{kpis['hottest']['city_name']} · {kpis['hottest']['date_key']}",
            accent="coral",
        )
    else:
        render_kpi("Hottest Day Recorded", "—", "No data", accent="coral")
with c2:
    render_kpi("Heatwaves Detected", f"{kpis['heatwave_count']:,}", "≥ 3 consecutive days with max ≥ 30 °C", accent="amber")
with c3:
    if kpis["cleanest"]:
        render_kpi(
            "Cleanest City (PM2.5)",
            kpis["cleanest"]["city_name"],
            f"{kpis['cleanest']['avg_pm25']:.2f} µg/m³ daily mean",
            accent="emerald",
        )
    else:
        render_kpi("Cleanest City (PM2.5)", "—", "No AQ data", accent="emerald")
with c4:
    if kpis["most_polluted"]:
        render_kpi(
            "Highest PM2.5 City",
            kpis["most_polluted"]["city_name"],
            f"{kpis['most_polluted']['avg_pm25']:.2f} µg/m³ daily mean",
            accent="indigo",
        )
    else:
        render_kpi("Highest PM2.5 City", "—", "No AQ data", accent="indigo")

st.markdown("")

left, right = st.columns([1.25, 1])

with left:
    map_metric = st.selectbox(
        "Color map markers by",
        ["avg_temp_c", "hot_days", "frost_days", "avg_pm25"],
        format_func=lambda m: {
            "avg_temp_c": "Mean Temperature (°C)",
            "hot_days": "Total Hot Days (≥30 °C)",
            "frost_days": "Total Frost Days (<0 °C)",
            "avg_pm25": "Avg Daily PM2.5 (µg/m³)",
        }[m],
    )
    if not map_df.empty:
        fig_map = px.scatter_geo(
            map_df,
            lat="latitude",
            lon="longitude",
            color=map_metric,
            size="hot_days" if map_metric != "frost_days" else "frost_days",
            size_max=24,
            hover_name="city_name",
            hover_data={
                "state_name": True,
                "avg_temp_c": ":.2f",
                "hot_days": True,
                "frost_days": True,
                "avg_pm25": ":.2f",
                "elevation_m": ":.1f",
                "latitude": False,
                "longitude": False,
            },
            color_continuous_scale="RdYlBu_r" if map_metric != "frost_days" else "Blues",
            scope="europe",
        )
        fig_map.update_geos(
            center=dict(lat=51.1, lon=10.4),
            projection_scale=11.5,
            bgcolor="rgba(226, 234, 246, 0.35)",
            showland=True,
            landcolor="#DCE5F2",
            showocean=True,
            oceancolor="rgba(203, 222, 244, 0.55)",
            showlakes=True,
            lakecolor="rgba(203, 222, 244, 0.55)",
            showcountries=True,
            countrycolor="#7C92B0",
            showcoastlines=True,
            coastlinecolor="#64748B",
        )
        apply_plotly_theme(fig_map, height=460, title="Germany State Capitals — Spatial Thermal & Air Profile")
        st.plotly_chart(fig_map, width="stretch")

with right:
    if not summer_df.empty:
        fig_sum = px.bar(
            summer_df,
            x="year",
            y="total_hot_days",
            text="total_hot_days",
            color="total_hot_days",
            color_continuous_scale="OrRd",
            labels={"year": "Year", "total_hot_days": "Hot Days"},
        )
        fig_sum.update_traces(textposition="outside")
        fig_sum.update_layout(coloraxis_showscale=False)
        apply_plotly_theme(fig_sum, height=495, title="Hot Days per Summer (Jun–Aug, ≥ 30 °C)")
        st.plotly_chart(fig_sum, width="stretch")

st.markdown("### **Top 20 Hottest Days Recorded**")
st.dataframe(
    hottest_df.rename(
        columns={
            "city_name": "City",
            "state_name": "State",
            "date_key": "Date (UTC)",
            "temp_max_c": "Max (°C)",
            "temp_mean_c": "Mean (°C)",
            "temp_min_c": "Min (°C)",
        }
    ),
    width="stretch",
    hide_index=True,
)
if not hottest_df.empty:
    st.download_button(
        "Download Top 20 Hottest Days (CSV)",
        data=hottest_df.to_csv(index=False).encode("utf-8"),
        file_name=f"top20_hottest_days_{start_yr}_{end_yr}.csv",
        mime="text/csv",
    )

counts = kpis.get("counts", {})
if counts:
    st.markdown(
        f"""
        <div class="note-box">
            <strong>Warehouse snapshot:</strong> {int(counts.get('weather_rows', 0)):,} daily weather rows ·
            {int(counts.get('air_hourly_rows', 0)):,} hourly air quality rows ·
            {int(counts.get('air_daily_rows', 0)):,} SQL-derived daily air quality rows.
            Daily pollutant means require at least <strong>18 of 24 hours</strong> present.
        </div>
        """,
        unsafe_allow_html=True,
    )

render_footer()
