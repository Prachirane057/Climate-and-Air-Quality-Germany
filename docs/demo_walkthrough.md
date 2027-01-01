# 10-Minute Demo Walkthrough

Follow this structured flow during evaluation:

1. **Problem & Architecture (1 min)**
   - Show [README.md](../README.md) and [docs/er_diagram.md](er_diagram.md).
   - Emphasize: 16 German state capitals, 2015–2025 daily weather + hourly air quality from free Open-Meteo APIs (CC BY 4.0), strict PostgreSQL star schema, zero API calls from Streamlit.
2. **Pipeline Engineering & Auditability (2 min)**
   - Walk through `plan_requests()` in `src/extract/openmeteo_client.py` (240 full / 32 incremental requests, 1s sleep, 429 backoff).
   - Highlight `COPY` staging + `INSERT ... ON CONFLICT` idempotency in `src/load/db.py` and SQL-only `fact_air_daily` rebuild inside one transaction (18/24h threshold).
   - Show `python -m src.verify_db` and **Data Health** page (`etl_run_log`, 14 rules in `dq_results`, completeness heatmap).
3. **Tests & Performance Proof (1.5 min)**
   - Run `pytest -v` (16 passing tests including hand-calculated 8h rolling ozone & heatwave gaps-and-islands).
   - Show `docs/explain_analyze.md` comparing Query 11 before/after `mv_o3_daily_max8h`.
4. **Interactive Streamlit Walkthrough (4.5 min)**
   - **Overview:** KPI cards, Germany map colored by mean temp / hot days / frost days / PM2.5, summer hot days bar, top 20 hottest days.
   - **Heatwave Calendar:** Pick a city & year, inspect daily max calendar heatmap and gaps-and-islands heatwave table.
   - **Warming Stripes:** Anomaly stripes, `REGR_SLOPE` °C/decade ranking, decade-half comparison, and 2-sentence WMO 30-year limitation.
   - **City Comparison:** Multi-metric radar, combined burden z-score ranking, monthly climate table.
   - **Air Quality:** Time series with WHO guideline lines and PM2.5 exceedance counts.
   - **Weather vs Pollution:** Scatter plot with OLS fit, wind/rain filter, hot vs cool day ozone comparison.
   - **SQL Explorer:** Live read-only query runner + CSV export.
5. **Key Limitations & Next Steps (1 min)**
   - 11 years is shorter than a 30-year WMO climate normal.
   - Open-Meteo reanalysis blends modeled and observed data; stretch comparison against DWD Bright Sky observations is ideal future work.
