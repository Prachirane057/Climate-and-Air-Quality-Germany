"""Air Quality — time series with guideline thresholds and exceedance counts."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from app.db import get_air_daily_series, get_cities, get_pm25_exceedances, get_year_bounds
from app.style import apply_plotly_theme, render_footer, render_hero, render_kpi

render_hero(
    "Air Quality & Guideline Exceedances",
    "Daily pollutant time series derived strictly in SQL from hourly Open-Meteo data (minimum 18/24 hours required for daily means).",
    eyebrow="ATMOSPHERIC MONITORING · WHO 24H THRESHOLDS",
)

POLLUTANT_META = {
    "pm25_mean": {"label": "PM2.5 (µg/m³)", "guideline": 15.0, "guideline_label": "WHO 24h Guideline (15 µg/m³)"},
    "pm10_mean": {"label": "PM10 (µg/m³)", "guideline": 45.0, "guideline_label": "WHO 24h Guideline (45 µg/m³)"},
    "no2_mean": {"label": "NO₂ (µg/m³)", "guideline": 25.0, "guideline_label": "WHO 24h Guideline (25 µg/m³)"},
    "o3_max8h": {"label": "O₃ Max 8-Hour Rolling Mean (µg/m³)", "guideline": 100.0, "guideline_label": "WHO 8h Peak Guideline (100 µg/m³)"},
}

cities_df = get_cities()
all_cities = cities_df["city_name"].tolist()
min_yr, max_yr = get_year_bounds()

with st.sidebar:
    st.header("Filters")
    pollutant = st.selectbox(
        "Pollutant",
        options=list(POLLUTANT_META.keys()),
        format_func=lambda k: POLLUTANT_META[k]["label"],
    )
    selected_cities = st.multiselect("Cities", options=all_cities, default=all_cities[:3])
    year_range = st.slider("Year Range", min_value=max(min_yr, 2022), max_value=max_yr, value=(max(min_yr, 2022), max_yr))

if not selected_cities:
    st.warning("Select at least one city in the sidebar.")
    st.stop()

meta = POLLUTANT_META[pollutant]
aq_df = get_air_daily_series(tuple(selected_cities), year_range[0], year_range[1])
exc_df = get_pm25_exceedances(tuple(all_cities), year_range[0], year_range[1])

c1, c2, c3 = st.columns(3)
with c1:
    valid_vals = aq_df[pollutant].dropna() if not aq_df.empty else []
    avg_val = f"{valid_vals.mean():.2f} µg/m³" if len(valid_vals) > 0 else "—"
    render_kpi(f"Mean {meta['label'].split(' ')[0]}", avg_val, "Selected cities & years", accent="teal")
with c2:
    above_cnt = int((aq_df[pollutant] > meta["guideline"]).sum()) if not aq_df.empty else 0
    render_kpi("Days Above Guideline", f"{above_cnt:,}", meta["guideline_label"], accent="coral")
with c3:
    peak_val = f"{valid_vals.max():.2f} µg/m³" if len(valid_vals) > 0 else "—"
    render_kpi("Peak Daily Value", peak_val, "Highest valid reading", accent="amber")

if not aq_df.empty:
    fig_ts = px.line(
        aq_df,
        x="date_key",
        y=pollutant,
        color="city_name",
        labels={"date_key": "Date (UTC)", pollutant: meta["label"], "city_name": "City"},
    )
    fig_ts.add_hline(
        y=meta["guideline"],
        line_dash="dash",
        line_color="#DC2626",
        annotation_text=meta["guideline_label"],
        annotation_position="top left",
    )
    apply_plotly_theme(fig_ts, height=460, title=f"Daily {meta['label']} Time Series vs Guideline")
    st.plotly_chart(fig_ts, width="stretch")
else:
    st.info("No air quality data available for the selected filters.")

if not exc_df.empty:
    exc_plot = exc_df.copy()
    exc_plot["year"] = exc_plot["year"].astype(str)
    fig_exc = px.bar(
        exc_plot,
        x="city_name",
        y="exceedance_days",
        color="year",
        barmode="group",
        labels={"city_name": "City", "exceedance_days": "Days > 15 µg/m³", "year": "Year"},
    )
    apply_plotly_theme(fig_exc, height=430, title="PM2.5 Exceedance Days (> 15 µg/m³ WHO Guideline) — All 16 Cities")
    fig_exc.update_layout(margin=dict(l=46, r=24, t=64, b=104), legend=dict(y=-0.28))
    st.plotly_chart(fig_exc, width="stretch")
    st.dataframe(exc_df, width="stretch", hide_index=True)
    st.download_button(
        "Download PM2.5 Exceedances (CSV)",
        data=exc_df.to_csv(index=False).encode("utf-8"),
        file_name=f"pm25_exceedances_{year_range[0]}_{year_range[1]}.csv",
        mime="text/csv",
    )

render_footer()
