"""Data Health — etl_run_log, dq_results, and air quality completeness heatmap."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from app.db import get_aq_completeness, get_dq_results, get_etl_run_log
from app.style import apply_plotly_theme, render_footer, render_hero, render_kpi

render_hero(
    "Data Health & Pipeline Observability",
    "Audit every ETL step (etl_run_log), verify all 14 data-quality rules (dq_results), and inspect hourly air quality completeness.",
    eyebrow="PIPELINE OBSERVABILITY · AUDIT LOGS",
)

run_df = get_etl_run_log()
dq_df = get_dq_results()
comp_df = get_aq_completeness()

latest_dq = dq_df[dq_df["run_id"] == dq_df["run_id"].iloc[0]] if not dq_df.empty else dq_df
passed_cnt = int(latest_dq["passed"].sum()) if not latest_dq.empty else 0
total_cnt = len(latest_dq)
err_failed = int(((~latest_dq["passed"]) & (latest_dq["severity"] == "ERROR")).sum()) if not latest_dq.empty else 0
avg_comp = float(comp_df["completeness_pct"].mean()) if not comp_df.empty else 0.0

c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi("ETL Runs Logged", f"{len(run_df):,}", "From etl_run_log", accent="indigo")
with c2:
    render_kpi("Latest DQ Pass Rate", f"{passed_cnt}/{total_cnt}", "Rules passing", accent="emerald")
with c3:
    render_kpi("ERROR Failures", f"{err_failed}", "0 required for mart refresh", accent="teal")
with c4:
    render_kpi("Avg AQ Completeness", f"{avg_comp:.1f}%", "Hours present per city/month", accent="amber")

st.subheader("Air Quality Monthly Completeness Heatmap (%)")
if not comp_df.empty:
    comp_df = comp_df.copy()
    comp_df["ym"] = comp_df["year"].astype(str) + "-" + comp_df["month"].astype(str).str.zfill(2)
    pivot = comp_df.pivot_table(index="city_name", columns="ym", values="completeness_pct", aggfunc="mean")
    fig_comp = go.Figure(
        data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=pivot.index,
            colorscale="Teal",
            zmin=80,
            zmax=100,
            colorbar=dict(title="% Hours"),
            hovertemplate="%{y} | %{x}: %{z:.2f}%<extra></extra>",
        )
    )
    apply_plotly_theme(fig_comp, height=470, title="Air Quality Hourly Completeness Heatmap (%)")
    st.plotly_chart(fig_comp, width="stretch")
else:
    st.info("No hourly air quality rows found yet.")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Data Quality Results (`dq_results`)")
    if not dq_df.empty:
        sev_filter = st.multiselect("Severity", ["ERROR", "WARN"], default=["ERROR", "WARN"])
        view_dq = dq_df[dq_df["severity"].isin(sev_filter)]
        st.dataframe(view_dq, width="stretch", hide_index=True, height=380)
    else:
        st.info("No data quality results recorded yet.")

with col2:
    st.subheader("ETL Execution Log (`etl_run_log`)")
    if not run_df.empty:
        st.dataframe(run_df, width="stretch", hide_index=True, height=420)
    else:
        st.info("No ETL runs logged yet.")

render_footer()
