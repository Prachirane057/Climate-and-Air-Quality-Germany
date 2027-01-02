"""Warming Stripes — annual mean temperature anomalies and REGR_SLOPE trends."""

from __future__ import annotations

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.db import get_annual_means_by_city, get_cities, get_decade_half_diff, get_warming_trends
from app.style import apply_plotly_theme, render_footer, render_hero, render_kpi

render_hero(
    "Warming Stripes & Trends",
    "Ed Hawkins-style temperature anomaly stripes (annual mean vs city 2015–2025 baseline), decade-half shifts, and SQL REGR_SLOPE trends.",
    eyebrow="LONG-TERM SIGNAL · LINEAR REGRESSION",
)

cities_df = get_cities()
all_cities = cities_df["city_name"].tolist()

with st.sidebar:
    st.header("Filters")
    focus_city = st.selectbox("Warming Stripes City", options=all_cities, index=0)
    compare_cities = st.multiselect("Trend Chart Cities", options=all_cities, default=all_cities[:6])

annual_df = get_annual_means_by_city(tuple(all_cities))
trends_df = get_warming_trends()
half_df = get_decade_half_diff()

st.markdown(
    """
    <div class="note-box">
        <strong>Scientific caveat (11-year window):</strong> WMO climate normals require at least <strong>30 years</strong>
        to filter out natural multi-year variability (e.g., North Atlantic Oscillation shifts and extreme summers).
        An 11-year series (2015–2025) captures observed warming within this sample, but is too short to establish long-term
        climate change rates on its own.
    </div>
    """,
    unsafe_allow_html=True,
)

city_annual = annual_df[annual_df["city_name"] == focus_city].sort_values("year").copy()
if not city_annual.empty:
    baseline = city_annual["annual_mean_c"].mean()
    city_annual["anomaly_c"] = city_annual["annual_mean_c"] - baseline
    row_trend = trends_df[trends_df["city_name"] == focus_city]
    row_half = half_df[half_df["city_name"] == focus_city]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi(f"{focus_city} Baseline", f"{baseline:.2f} °C", "2015–2025 annual mean", accent="teal")
    with c2:
        val = f"{float(row_trend['deg_per_decade'].iloc[0]):+.2f} °C/dec" if not row_trend.empty else "—"
        render_kpi("Observed Trend", val, "SQL REGR_SLOPE × 10", accent="coral")
    with c3:
        r2 = f"{float(row_trend['r_squared'].iloc[0]):.2f}" if not row_trend.empty else "—"
        render_kpi("Trend Fit (R²)", r2, "Linear fit over 11 years", accent="indigo")
    with c4:
        diff = f"{float(row_half['diff_c'].iloc[0]):+.2f} °C" if not row_half.empty else "—"
        render_kpi("2020–25 vs 2015–19", diff, "Decade-half difference", accent="amber")

    st.subheader(f"Warming Stripes — {focus_city}")
    z = [city_annual["anomaly_c"].tolist()]
    years = city_annual["year"].tolist()
    max_abs = max(abs(city_annual["anomaly_c"]).max(), 0.5)

    fig_stripes = go.Figure(
        data=go.Heatmap(
            z=z,
            x=years,
            y=[focus_city],
            colorscale="RdBu_r",
            zmid=0.0,
            zmin=-max_abs,
            zmax=max_abs,
            colorbar=dict(title="Anomaly °C"),
            hovertemplate="Year %{x}: %{z:+.2f} °C vs 2015–25 mean<extra></extra>",
        )
    )
    fig_stripes.update_layout(
        title=dict(
            text=f"<b>Warming Stripes — {focus_city} (2015–2025 Anomalies)</b>",
            x=0.01,
            y=0.95,
            xanchor="left",
            font=dict(family="IBM Plex Sans, sans-serif", size=15.5, color="#0F172A"),
        ),
        paper_bgcolor="rgba(241, 245, 249, 0.65)",
        plot_bgcolor="rgba(226, 234, 246, 0.42)",
        yaxis=dict(visible=False),
        xaxis=dict(dtick=1, title="", color="#1E293B"),
        height=250,
        margin=dict(l=18, r=18, t=54, b=36),
    )
    st.plotly_chart(fig_stripes, width="stretch")

    st.subheader(f"Annual Mean Temperature Anomaly Bar Chart — {focus_city}")
    fig_anom = px.bar(
        city_annual,
        x="year",
        y="anomaly_c",
        color="anomaly_c",
        color_continuous_scale="RdBu_r",
        color_continuous_midpoint=0,
        labels={"year": "Year", "anomaly_c": "Anomaly (°C vs city mean)"},
    )
    fig_anom.add_hline(y=0, line_dash="solid", line_color="#334155")
    fig_anom.update_xaxes(dtick=1)
    apply_plotly_theme(fig_anom, height=330, title=f"Annual Mean Temperature Anomaly — {focus_city}")
    st.plotly_chart(fig_anom, width="stretch")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Warming Rate Ranking (°C per Decade)")
    if not trends_df.empty:
        fig_tr = px.bar(
            trends_df.sort_values("deg_per_decade"),
            x="deg_per_decade",
            y="city_name",
            orientation="h",
            color="deg_per_decade",
            color_continuous_scale="Reds",
            text="deg_per_decade",
            labels={"deg_per_decade": "°C / Decade", "city_name": "City"},
        )
        fig_tr.update_traces(texttemplate="%{text:+.2f}", textposition="outside")
        fig_tr.update_layout(coloraxis_showscale=False)
        apply_plotly_theme(fig_tr, height=460, title="Observed Warming Rate Ranking (°C per Decade)")
        st.plotly_chart(fig_tr, width="stretch")

with col2:
    st.subheader("Decade-Half Shift (2015–2019 vs 2020–2025)")
    if not half_df.empty:
        st.dataframe(
            half_df.rename(
                columns={
                    "city_name": "City",
                    "avg_2015_2019": "2015–2019 (°C)",
                    "avg_2020_2025": "2020–2025 (°C)",
                    "diff_c": "Δ (°C)",
                }
            ),
            width="stretch",
            hide_index=True,
            height=450,
        )

if compare_cities:
    st.subheader("Annual Mean Temperature Trajectory")
    sub = annual_df[annual_df["city_name"].isin(compare_cities)]
    fig_line = px.line(
        sub,
        x="year",
        y="annual_mean_c",
        color="city_name",
        markers=True,
        labels={"year": "Year", "annual_mean_c": "Annual Mean (°C)", "city_name": "City"},
    )
    fig_line.update_xaxes(dtick=1)
    apply_plotly_theme(fig_line, height=390, title="Annual Mean Temperature Trajectory (°C)")
    st.plotly_chart(fig_line, width="stretch")

render_footer()
