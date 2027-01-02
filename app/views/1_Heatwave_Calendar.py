"""Heatwave Calendar — daily maximum calendar heatmap and gaps-and-islands table."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.db import (
    get_all_cities_daily_avg,
    get_cities,
    get_city_month_max_matrix,
    get_daily_weather_for_city,
    get_heatwaves,
    get_year_bounds,
)
from app.style import apply_plotly_theme, render_footer, render_hero, render_kpi

render_hero(
    "Heatwave Calendar",
    "Daily maximum temperature heatmap and every heatwave (≥ 3 consecutive days with max ≥ 30 °C) detected via SQL gaps-and-islands.",
    eyebrow="THERMAL EXTREMES · GAPS-AND-ISLANDS SQL",
)

cities_df = get_cities()
all_cities = cities_df["city_name"].tolist()
min_yr, max_yr = get_year_bounds()

with st.sidebar:
    st.header("Filters")
    focus_city = st.selectbox(
        "Calendar City",
        options=["All Cities (Daily Avg)"] + all_cities,
        index=0,
        help="Pick one city or view the daily average across all 16 capitals.",
    )
    cal_year = st.slider("Calendar Year", min_value=min_yr, max_value=max_yr, value=max_yr)
    table_cities = st.multiselect(
        "Table & Overview Cities",
        options=all_cities,
        default=all_cities,
        help="Applies to KPI cards, the 16-city monthly heatmap, the heatwaves table, and the yearly chart.",
    )
    year_range = st.slider("Table Year Range", min_value=min_yr, max_value=max_yr, value=(min_yr, max_yr))
    min_days = st.slider("Minimum Heatwave Length (days)", min_value=3, max_value=10, value=3)

selected_table_cities = tuple(table_cities or all_cities)
if focus_city == "All Cities (Daily Avg)":
    daily_df = get_all_cities_daily_avg(cal_year)
    city_hw = pd.DataFrame()
else:
    daily_df = get_daily_weather_for_city(focus_city, cal_year, cal_year)

hw_df = get_heatwaves(selected_table_cities, year_range[0], year_range[1], min_days=min_days)
if focus_city != "All Cities (Daily Avg)":
    city_hw = hw_df[(hw_df["city_name"] == focus_city) & (hw_df["year"] == cal_year)] if not hw_df.empty else pd.DataFrame()
else:
    city_hw = hw_df[hw_df["year"] == cal_year] if not hw_df.empty else pd.DataFrame()

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi("Heatwaves (Selection)", f"{len(hw_df):,}", f"{year_range[0]}–{year_range[1]} · ≥{min_days} days", accent="amber")
with c2:
    if not hw_df.empty:
        longest = hw_df.sort_values(["length_days", "peak_temp_c"], ascending=False).iloc[0]
        render_kpi("Longest Heatwave", f"{int(longest['length_days'])} days", f"{longest['city_name']} ({longest['start_date']})", accent="coral")
    else:
        render_kpi("Longest Heatwave", "—", "No heatwaves", accent="coral")
with c3:
    if not hw_df.empty:
        peak = hw_df.sort_values("peak_temp_c", ascending=False).iloc[0]
        render_kpi("Highest Heatwave Peak", f"{float(peak['peak_temp_c']):.1f} °C", f"{peak['city_name']} · {peak['year']}", accent="coral")
    else:
        render_kpi("Highest Heatwave Peak", "—", "No heatwaves", accent="coral")
with c4:
    render_kpi(f"{focus_city} ({cal_year})", f"{len(city_hw)}", "heatwaves in calendar year", accent="indigo")

if not daily_df.empty:
    cal = daily_df.copy()
    cal["date"] = pd.to_datetime(cal["date_key"])
    cal["month_name"] = cal["date"].dt.strftime("%b")
    cal["day"] = cal["date"].dt.day
    month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    pivot = cal.pivot_table(index="month_name", columns="day", values="temp_max_c", aggfunc="mean")
    pivot = pivot.reindex(month_order)

    fig_cal = go.Figure(
        data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=pivot.index,
            colorscale="RdYlBu_r",
            zmid=15,
            xgap=2,
            ygap=2,
            colorbar=dict(
                title=dict(text="<b>Max °C</b>", side="right", font=dict(size=12, color="#0F172A")),
                thickness=18,
                len=0.92,
                x=1.02,
                tickfont=dict(family="IBM Plex Mono, monospace", size=11, color="#0F172A"),
                outlinewidth=1,
                outlinecolor="rgba(30, 58, 95, 0.18)",
            ),
            hovertemplate="<b>%{y} %{x}, " + str(cal_year) + "</b><br>Max Temp: %{z:.1f} °C<extra></extra>",
        )
    )
    apply_plotly_theme(
        fig_cal,
        height=540,
        title=f"Daily Maximum Temperature Calendar — {focus_city} ({cal_year})",
    )
    fig_cal.update_layout(
        margin=dict(l=56, r=96, t=68, b=58),
        yaxis=dict(
            autorange="reversed",
            showgrid=False,
            tickfont=dict(family="IBM Plex Sans, sans-serif", size=12, color="#0F172A"),
        ),
        xaxis=dict(
            title=dict(text="Day of Month", font=dict(size=12, color="#1E3A5F")),
            dtick=1,
            showgrid=False,
            tickfont=dict(family="IBM Plex Mono, monospace", size=11, color="#1E293B"),
        ),
    )
    st.plotly_chart(fig_cal, width="stretch")
else:
    st.info("No weather data found for the selected city and year.")

# Show ALL selected cities side-by-side in a monthly max temperature matrix
matrix_df = get_city_month_max_matrix(selected_table_cities, cal_year)
if not matrix_df.empty:
    month_labels = {
        1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
        7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
    }
    m_df = matrix_df.copy()
    m_df["month_name"] = m_df["month"].map(month_labels)
    m_pivot = m_df.pivot_table(index="city_name", columns="month_name", values="avg_max_c", aggfunc="mean")
    m_pivot = m_pivot.reindex(columns=list(month_labels.values()))

    fig_matrix = go.Figure(
        data=go.Heatmap(
            z=m_pivot.values,
            x=m_pivot.columns,
            y=m_pivot.index,
            colorscale="RdYlBu_r",
            zmid=15,
            xgap=2,
            ygap=2,
            colorbar=dict(
                title=dict(text="<b>Avg Max °C</b>", side="right", font=dict(size=12, color="#0F172A")),
                thickness=18,
                len=0.92,
                x=1.02,
                tickfont=dict(family="IBM Plex Mono, monospace", size=11, color="#0F172A"),
                outlinewidth=1,
                outlinecolor="rgba(30, 58, 95, 0.18)",
            ),
            hovertemplate="<b>%{y} — %{x} " + str(cal_year) + "</b><br>Avg Max Temp: %{z:.1f} °C<extra></extra>",
        )
    )
    apply_plotly_theme(
        fig_matrix,
        height=max(420, 26 * len(m_pivot.index) + 120),
        title=f"All Selected Cities — Monthly Avg Maximum Temperature ({cal_year})",
    )
    fig_matrix.update_layout(
        margin=dict(l=98, r=104, t=68, b=52),
        xaxis=dict(title="", showgrid=False, tickfont=dict(family="IBM Plex Sans, sans-serif", size=12, color="#0F172A")),
        yaxis=dict(title="", showgrid=False, tickfont=dict(family="IBM Plex Sans, sans-serif", size=11.5, color="#0F172A")),
    )
    st.plotly_chart(fig_matrix, width="stretch")

left, right = st.columns([1.3, 1])

with left:
    st.subheader("Detected Heatwaves (Gaps-and-Islands SQL)")
    if not hw_df.empty:
        st.dataframe(
            hw_df.rename(
                columns={
                    "city_name": "City",
                    "start_date": "Start Date",
                    "end_date": "End Date",
                    "year": "Year",
                    "length_days": "Length (days)",
                    "peak_temp_c": "Peak (°C)",
                }
            ),
            width="stretch",
            hide_index=True,
        )
        st.download_button(
            "Download Heatwaves (CSV)",
            data=hw_df.to_csv(index=False).encode("utf-8"),
            file_name=f"heatwaves_{year_range[0]}_{year_range[1]}.csv",
            mime="text/csv",
        )
    else:
        st.info("No heatwaves match the current filters.")

with right:
    st.subheader("Longest Heatwave per Year")
    if not hw_df.empty:
        yearly_longest = (
            hw_df.sort_values(["year", "length_days", "peak_temp_c"], ascending=[True, False, False])
            .groupby("year", as_index=False)
            .first()
        )
        fig_yr = px.bar(
            yearly_longest,
            x="year",
            y="length_days",
            color="city_name",
            text="length_days",
            labels={"year": "Year", "length_days": "Longest Heatwave (days)", "city_name": "City"},
        )
        fig_yr.update_traces(textposition="outside")
        apply_plotly_theme(fig_yr, height=430, title="Longest Heatwave per Year Across All Selected Cities")
        fig_yr.update_layout(margin=dict(l=46, r=24, t=64, b=108), legend=dict(y=-0.26))
        st.plotly_chart(fig_yr, width="stretch")

        top_counts = yearly_longest["city_name"].value_counts().reset_index()
        top_counts.columns = ["City", "Years with Longest Heatwave"]
        st.dataframe(top_counts, width="stretch", hide_index=True)

render_footer()
