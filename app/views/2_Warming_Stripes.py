"""Warming Stripes — single-city or all-16-cities anomaly stripes and REGR_SLOPE trends."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.db import get_annual_means_by_city, get_cities, get_decade_half_diff, get_warming_trends
from app.style import apply_plotly_theme, render_footer, render_hero, render_kpi

ALL_OPTION = "All Cities (16-City Mean)"

render_hero(
    "Warming Stripes & Trends",
    "Annual mean temperature anomaly stripes (vs 2015–2025 baseline), decade-half shifts, and SQL REGR_SLOPE trends across all 16 capitals.",
    eyebrow="LONG-TERM SIGNAL · LINEAR REGRESSION",
)

cities_df = get_cities()
all_cities = cities_df["city_name"].tolist()

with st.sidebar:
    st.header("Filters")
    focus_city = st.selectbox(
        "Warming Stripes City",
        options=[ALL_OPTION] + all_cities,
        index=0,
        help="Choose All Cities to view stacked warming stripes and aggregate KPIs for all 16 capitals.",
    )
    compare_cities = st.multiselect(
        "Trend Chart Cities",
        options=all_cities,
        default=all_cities,
    )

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

if not annual_df.empty:
    if focus_city == ALL_OPTION:
        series_df = annual_df.groupby("year", as_index=False)["annual_mean_c"].mean().sort_values("year")
        baseline = float(series_df["annual_mean_c"].mean())
        series_df["anomaly_c"] = series_df["annual_mean_c"] - baseline
        trend_val = f"{float(trends_df['deg_per_decade'].mean()):+.2f} °C/dec" if not trends_df.empty else "—"
        r2_val = f"{float(trends_df['r_squared'].mean()):.2f}" if not trends_df.empty else "—"
        diff_val = f"{float(half_df['diff_c'].mean()):+.2f} °C" if not half_df.empty else "—"
        scope_label = "All 16 Cities"

        # Compute per-city anomaly matrix for stacked 16-city warming stripes
        city_baselines = annual_df.groupby("city_name")["annual_mean_c"].transform("mean")
        matrix_df = annual_df.assign(anomaly_c=annual_df["annual_mean_c"] - city_baselines)
        pivot = matrix_df.pivot_table(index="city_name", columns="year", values="anomaly_c", aggfunc="mean")
        max_abs = max(float(matrix_df["anomaly_c"].abs().max()), 0.5)
        z_vals = pivot.values
        x_vals = pivot.columns.tolist()
        y_vals = pivot.index.tolist()
        stripes_height = 520
        stripes_title = "Warming Stripes — All 16 German State Capitals (2015–2025 Anomalies)"
        hover_tpl = "<b>%{y} · %{x}</b><br>Anomaly: %{z:+.2f} °C vs city mean<extra></extra>"
        show_y = True
    else:
        series_df = annual_df[annual_df["city_name"] == focus_city].sort_values("year").copy()
        baseline = float(series_df["annual_mean_c"].mean())
        series_df["anomaly_c"] = series_df["annual_mean_c"] - baseline
        row_trend = trends_df[trends_df["city_name"] == focus_city]
        row_half = half_df[half_df["city_name"] == focus_city]
        trend_val = f"{float(row_trend['deg_per_decade'].iloc[0]):+.2f} °C/dec" if not row_trend.empty else "—"
        r2_val = f"{float(row_trend['r_squared'].iloc[0]):.2f}" if not row_trend.empty else "—"
        diff_val = f"{float(row_half['diff_c'].iloc[0]):+.2f} °C" if not row_half.empty else "—"
        scope_label = focus_city

        max_abs = max(float(series_df["anomaly_c"].abs().max()), 0.5)
        z_vals = [series_df["anomaly_c"].tolist()]
        x_vals = series_df["year"].tolist()
        y_vals = [focus_city]
        stripes_height = 250
        stripes_title = f"Warming Stripes — {focus_city} (2015–2025 Anomalies)"
        hover_tpl = "<b>Year %{x}</b><br>Anomaly: %{z:+.2f} °C vs 2015–25 mean<extra></extra>"
        show_y = False

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi(f"{scope_label} Baseline", f"{baseline:.2f} °C", "2015–2025 annual mean", accent="teal")
    with c2:
        render_kpi("Observed Trend", trend_val, "SQL REGR_SLOPE × 10", accent="coral")
    with c3:
        render_kpi("Trend Fit (R²)", r2_val, "Linear fit over 11 years", accent="indigo")
    with c4:
        render_kpi("2020–25 vs 2015–19", diff_val, "Decade-half difference", accent="amber")

    fig_stripes = go.Figure(
        data=go.Heatmap(
            z=z_vals,
            x=x_vals,
            y=y_vals,
            colorscale="RdBu_r",
            zmid=0.0,
            zmin=-max_abs,
            zmax=max_abs,
            xgap=1,
            ygap=2 if focus_city == ALL_OPTION else 0,
            colorbar=dict(
                title=dict(text="<b>Anomaly °C</b>", side="right", font=dict(size=12, color="#0F172A")),
                thickness=16,
                len=0.92,
                x=1.02,
                tickfont=dict(family="IBM Plex Mono, monospace", size=11, color="#0F172A"),
                outlinewidth=1,
                outlinecolor="rgba(30, 58, 95, 0.18)",
            ),
            hovertemplate=hover_tpl,
        )
    )
    apply_plotly_theme(fig_stripes, height=stripes_height, title=stripes_title)
    fig_stripes.update_layout(
        margin=dict(l=98 if show_y else 24, r=104, t=64, b=46),
        yaxis=dict(visible=show_y, showgrid=False, tickfont=dict(family="IBM Plex Sans, sans-serif", size=11.5, color="#0F172A")),
        xaxis=dict(dtick=1, title="", showgrid=False, tickfont=dict(family="IBM Plex Mono, monospace", size=11, color="#1E293B")),
    )
    st.plotly_chart(fig_stripes, width="stretch")

    fig_anom = px.bar(
        series_df,
        x="year",
        y="anomaly_c",
        color="anomaly_c",
        color_continuous_scale="RdBu_r",
        color_continuous_midpoint=0,
        labels={"year": "Year", "anomaly_c": "Anomaly (°C vs baseline)"},
    )
    fig_anom.add_hline(y=0, line_dash="solid", line_color="#334155")
    fig_anom.update_xaxes(dtick=1)
    apply_plotly_theme(fig_anom, height=340, title=f"Annual Mean Temperature Anomaly — {scope_label}")
    fig_anom.update_layout(margin=dict(l=48, r=90, t=62, b=52))
    st.plotly_chart(fig_anom, width="stretch")

col1, col2 = st.columns(2)
with col1:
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
        apply_plotly_theme(fig_tr, height=480, title="Observed Warming Rate Ranking (°C per Decade)")
        st.plotly_chart(fig_tr, width="stretch")

with col2:
    st.markdown("### **Decade-Half Shift (2015–2019 vs 2020–2025)**")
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
    apply_plotly_theme(fig_line, height=460, title="Annual Mean Temperature Trajectory (°C)")
    fig_line.update_layout(margin=dict(l=48, r=24, t=64, b=118), legend=dict(y=-0.24))
    st.plotly_chart(fig_line, width="stretch")

render_footer()
