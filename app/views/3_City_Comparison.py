"""City Comparison — multi-metric radar, bars, diurnal range, monthly table, and z-score burden."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.db import get_cities, get_city_comparison_metrics, get_monthly_climate, get_year_bounds
from app.style import apply_plotly_theme, render_footer, render_hero

render_hero(
    "City Comparison & Combined Burden",
    "Rank the 16 state capitals by hot days, frost days, rainfall, sunshine, diurnal range, PM2.5, and combined z-score burden.",
    eyebrow="BENCHMARKING · COMPOSITE Z-SCORES",
)

cities_df = get_cities()
all_cities = cities_df["city_name"].tolist()
min_yr, max_yr = get_year_bounds()

with st.sidebar:
    st.header("Filters")
    selected_cities = st.multiselect("Cities", options=all_cities, default=all_cities)
    year_range = st.slider("Year Range", min_value=min_yr, max_value=max_yr, value=(min_yr, max_yr))
    radar_cities = st.multiselect("Radar Highlight Cities (max 5)", options=selected_cities or all_cities, default=(selected_cities or all_cities)[:4])
    monthly_city = st.selectbox("Monthly Climate Table City", options=all_cities, index=0)

if not selected_cities:
    st.warning("Select at least one city in the sidebar.")
    st.stop()

metrics_df = get_city_comparison_metrics(tuple(selected_cities), year_range[0], year_range[1])

col_left, col_right = st.columns([1.05, 1.15])

with col_left:
    st.subheader("Normalized Multi-Metric Radar")
    if not metrics_df.empty and radar_cities:
        radar_cols = [
            ("hot_days_yr", "Hot Days/yr"),
            ("rain_mm_yr", "Rain (mm/yr)"),
            ("sunshine_hrs_yr", "Sunshine (h/yr)"),
            ("frost_days_yr", "Frost Days/yr"),
            ("avg_pm25", "PM2.5 (µg/m³)"),
        ]
        norm = metrics_df.copy()
        for col, _ in radar_cols:
            cmin, cmax = norm[col].min(), norm[col].max()
            norm[col] = (norm[col] - cmin) / (cmax - cmin) if pd.notna(cmax) and cmax > cmin else 0.5

        fig_radar = go.Figure()
        for city in radar_cities[:5]:
            row = norm[norm["city_name"] == city]
            if row.empty:
                continue
            vals = [float(row[col].iloc[0]) for col, _ in radar_cols]
            labels = [lbl for _, lbl in radar_cols]
            fig_radar.add_trace(
                go.Scatterpolar(
                    r=vals + [vals[0]],
                    theta=labels + [labels[0]],
                    fill="toself",
                    name=city,
                )
            )
        fig_radar.update_layout(
            polar=dict(
                bgcolor="rgba(226, 234, 246, 0.35)",
                radialaxis=dict(visible=True, range=[0, 1], gridcolor="rgba(30, 58, 95, 0.14)"),
                angularaxis=dict(gridcolor="rgba(30, 58, 95, 0.14)"),
            )
        )
        apply_plotly_theme(fig_radar, height=470, title="Normalized Multi-Metric Climate & PM2.5 Radar")
        fig_radar.update_layout(margin=dict(l=48, r=48, t=72, b=96), legend=dict(y=-0.16))
        st.plotly_chart(fig_radar, width="stretch")

with col_right:
    st.markdown("### **Combined Burden Score**")
    if not metrics_df.empty:
        fig_burden = px.bar(
            metrics_df.sort_values("combined_burden"),
            x="combined_burden",
            y="city_name",
            orientation="h",
            color="combined_burden",
            color_continuous_scale="RdYlGn_r",
            color_continuous_midpoint=0,
            text="combined_burden",
            labels={"combined_burden": "Combined Z-Score", "city_name": "City"},
        )
        fig_burden.update_traces(texttemplate="%{text:+.2f}", textposition="outside")
        fig_burden.update_layout(coloraxis_showscale=False)
        apply_plotly_theme(fig_burden, height=470, title="Combined Burden Score (Avg Z-Score: Hot Days + PM2.5)")
        st.plotly_chart(fig_burden, width="stretch")

st.subheader("Metric Breakdown Comparison")
bar_metric = st.selectbox(
    "Choose metric to rank",
    ["hot_days_yr", "summer_days_yr", "frost_days_yr", "rain_mm_yr", "sunshine_hrs_yr", "diurnal_range_c", "avg_pm25"],
    format_func=lambda m: {
        "hot_days_yr": "Hot Days per Year (max ≥ 30 °C)",
        "summer_days_yr": "Summer Days per Year (max ≥ 25 °C)",
        "frost_days_yr": "Frost Days per Year (min < 0 °C)",
        "rain_mm_yr": "Average Annual Rainfall (mm)",
        "sunshine_hrs_yr": "Average Annual Sunshine (hours)",
        "diurnal_range_c": "Average Daily Temperature Range (°C)",
        "avg_pm25": "Average Daily PM2.5 (µg/m³)",
    }[m],
)
if not metrics_df.empty:
    fig_bar = px.bar(
        metrics_df.sort_values(bar_metric, ascending=False),
        x="city_name",
        y=bar_metric,
        color=bar_metric,
        color_continuous_scale="Tealgrn",
        text=bar_metric,
        labels={"city_name": "City"},
    )
    fig_bar.update_traces(textposition="outside")
    fig_bar.update_layout(coloraxis_showscale=False)
    apply_plotly_theme(fig_bar, height=380, title=f"City Ranking — {bar_metric.replace('_', ' ').title()}")
    st.plotly_chart(fig_bar, width="stretch")

st.subheader(f"Monthly Climate Profile — {monthly_city} ({year_range[0]}–{year_range[1]})")
monthly_df = get_monthly_climate(monthly_city, year_range[0], year_range[1])
if not monthly_df.empty:
    st.dataframe(
        monthly_df.rename(
            columns={
                "month": "Month",
                "avg_max_c": "Avg Max (°C)",
                "avg_min_c": "Avg Min (°C)",
                "avg_mean_c": "Avg Mean (°C)",
                "avg_monthly_rain_mm": "Avg Monthly Rain (mm)",
                "avg_monthly_sunshine_h": "Avg Monthly Sunshine (h)",
            }
        ),
        width="stretch",
        hide_index=True,
    )

st.markdown("### **Full City Metrics & Z-Scores Table**")
st.dataframe(metrics_df, width="stretch", hide_index=True)
if not metrics_df.empty:
    st.download_button(
        "Download City Metrics (CSV)",
        data=metrics_df.to_csv(index=False).encode("utf-8"),
        file_name=f"city_comparison_{year_range[0]}_{year_range[1]}.csv",
        mime="text/csv",
    )

render_footer()
