"""SQL Explorer — browse all 16 analytical SQL queries and export results as CSV."""

from __future__ import annotations

import streamlit as st
from sqlalchemy import text

from app.db import get_engine
from app.style import inject_css, render_footer, render_hero

st.set_page_config(page_title="SQL Explorer", page_icon="🧮", layout="wide")
inject_css()

render_hero(
    "SQL Query Explorer (16 Capstone Queries)",
    "Inspect and run the exact read-only PostgreSQL analytical queries powering every KPI and chart in this app.",
)

QUERIES = {
    "Q1 — City & Year Summary": """
SELECT c.city_name, d.year,
       ROUND(AVG(w.temp_mean_c)::numeric, 2) AS avg_temp_c,
       COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0) AS hot_days,
       COUNT(*) FILTER (WHERE w.temp_max_c >= 25.0) AS summer_days,
       COUNT(*) FILTER (WHERE w.temp_min_c < 0.0)   AS frost_days,
       ROUND(SUM(w.precipitation_mm)::numeric, 1)   AS total_rain_mm
FROM fact_weather_daily w
JOIN dim_city c ON c.city_id = w.city_id
JOIN dim_date d ON d.date_key = w.date_key
GROUP BY c.city_name, d.year
ORDER BY c.city_name, d.year;""",
    "Q2 — Top 20 Hottest Days": """
SELECT c.city_name, c.state_name, w.date_key, w.temp_max_c, w.temp_mean_c, w.temp_min_c
FROM fact_weather_daily w
JOIN dim_city c ON c.city_id = w.city_id
WHERE w.temp_max_c IS NOT NULL
ORDER BY w.temp_max_c DESC, w.date_key ASC
LIMIT 20;""",
    "Q3 — Decade-Half Comparison (2015–19 vs 2020–25)": """
SELECT c.city_name,
       ROUND(AVG(w.temp_mean_c) FILTER (WHERE d.year BETWEEN 2015 AND 2019)::numeric, 3) AS avg_2015_2019,
       ROUND(AVG(w.temp_mean_c) FILTER (WHERE d.year BETWEEN 2020 AND 2025)::numeric, 3) AS avg_2020_2025,
       ROUND((AVG(w.temp_mean_c) FILTER (WHERE d.year BETWEEN 2020 AND 2025)
              - AVG(w.temp_mean_c) FILTER (WHERE d.year BETWEEN 2015 AND 2019))::numeric, 3) AS diff_c
FROM fact_weather_daily w
JOIN dim_city c ON c.city_id = w.city_id
JOIN dim_date d ON d.date_key = w.date_key
GROUP BY c.city_name
ORDER BY diff_c DESC;""",
    "Q4 — Hot Days per Summer": """
SELECT d.year,
       COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0) AS total_hot_days_all_cities,
       ROUND(COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0)::numeric / COUNT(DISTINCT w.city_id), 2) AS avg_per_city
FROM fact_weather_daily w
JOIN dim_date d ON d.date_key = w.date_key
WHERE d.meteorological_season = 'summer'
GROUP BY d.year
ORDER BY total_hot_days_all_cities DESC;""",
    "Q6 — Largest Average Diurnal Range": """
SELECT c.city_name,
       ROUND(AVG(w.temp_max_c - w.temp_min_c)::numeric, 2) AS avg_diurnal_range_c,
       ROUND(MAX(w.temp_max_c - w.temp_min_c)::numeric, 2) AS max_diurnal_range_c
FROM fact_weather_daily w
JOIN dim_city c ON c.city_id = w.city_id
WHERE w.temp_max_c IS NOT NULL AND w.temp_min_c IS NOT NULL
GROUP BY c.city_name
ORDER BY avg_diurnal_range_c DESC;""",
    "Q9 — Warming Trend (REGR_SLOPE °C/decade)": """
WITH annual AS (
    SELECT c.city_name, d.year::double precision AS year_fraction,
           AVG(w.temp_mean_c)::double precision AS annual_mean_c
    FROM fact_weather_daily w
    JOIN dim_city c ON c.city_id = w.city_id
    JOIN dim_date d ON d.date_key = w.date_key
    WHERE w.temp_mean_c IS NOT NULL
    GROUP BY c.city_name, d.year
)
SELECT city_name,
       ROUND(REGR_SLOPE(annual_mean_c, year_fraction)::numeric, 4) AS deg_per_year,
       ROUND((REGR_SLOPE(annual_mean_c, year_fraction) * 10)::numeric, 3) AS deg_per_decade,
       ROUND(REGR_R2(annual_mean_c, year_fraction)::numeric, 3) AS r_squared
FROM annual
GROUP BY city_name
ORDER BY deg_per_decade DESC;""",
    "Q12 — Wind/PM10 Correlation & Rain vs Dry": """
SELECT c.city_name,
       ROUND(CORR(w.wind_max_kmh::double precision, a.pm10_mean::double precision)::numeric, 3) AS corr_wind_pm10,
       ROUND(AVG(a.pm10_mean) FILTER (WHERE w.precipitation_mm > 1.0)::numeric, 2) AS pm10_rain_day,
       ROUND(AVG(a.pm10_mean) FILTER (WHERE w.precipitation_mm <= 1.0)::numeric, 2) AS pm10_dry_day
FROM fact_weather_daily w
JOIN fact_air_daily a ON a.city_id = w.city_id AND a.date_key = w.date_key
JOIN dim_city c ON c.city_id = w.city_id
WHERE a.pm10_mean IS NOT NULL
GROUP BY c.city_name
ORDER BY corr_wind_pm10 ASC;""",
    "Q13 — Ozone: Hot (≥30 °C) vs Cool (<25 °C) Days": """
SELECT c.city_name,
       ROUND(AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c >= 30.0)::numeric, 2) AS o3_hot_ge30,
       ROUND(AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c < 25.0)::numeric, 2) AS o3_cool_lt25
FROM fact_weather_daily w
JOIN fact_air_daily a ON a.city_id = w.city_id AND a.date_key = w.date_key
JOIN dim_city c ON c.city_id = w.city_id
GROUP BY c.city_name
ORDER BY o3_hot_ge30 DESC NULLS LAST;""",
    "Q14 — Combined Burden Z-Score Ranking": """
WITH city_metrics AS (
    SELECT c.city_name,
           COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0)::double precision / NULLIF(COUNT(DISTINCT d.year), 0) AS hot_days_per_year,
           AVG(a.pm25_mean)::double precision AS avg_pm25
    FROM dim_city c
    JOIN fact_weather_daily w ON w.city_id = c.city_id
    JOIN dim_date d ON d.date_key = w.date_key
    LEFT JOIN fact_air_daily a ON a.city_id = w.city_id AND a.date_key = w.date_key
    GROUP BY c.city_name
), stats AS (
    SELECT AVG(hot_days_per_year) AS mu_hot, STDDEV_POP(hot_days_per_year) AS sd_hot,
           AVG(avg_pm25) AS mu_pm, STDDEV_POP(avg_pm25) AS sd_pm
    FROM city_metrics
)
SELECT m.city_name,
       ROUND(m.hot_days_per_year::numeric, 2) AS hot_days_per_year,
       ROUND(m.avg_pm25::numeric, 2) AS avg_pm25_ugm3,
       ROUND((((m.hot_days_per_year - s.mu_hot) / NULLIF(s.sd_hot, 0))
              + ((m.avg_pm25 - s.mu_pm) / NULLIF(s.sd_pm, 0))) / 2.0::numeric, 3) AS combined_burden
FROM city_metrics m CROSS JOIN stats s
ORDER BY combined_burden DESC;""",
}

choice = st.selectbox("Select an analytical query", list(QUERIES.keys()))
sql = QUERIES[choice].strip()
st.code(sql, language="sql")

if st.button("Run Query", type="primary"):
    try:
        import pandas as pd

        with get_engine().connect() as conn:
            df = pd.read_sql_query(text(sql), conn)
        st.success(f"Returned {len(df):,} rows from PostgreSQL.")
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            label="Download results as CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=f"{choice.split(' ')[0].lower()}_results.csv",
            mime="text/csv",
        )
    except Exception as exc:
        st.error(f"Query failed: `{exc}`")

render_footer()
