"""SQL-only cached data access layer for the Streamlit application.

Per project rules, this module NEVER calls any external HTTP API.
Every query reads from PostgreSQL and is cached with @st.cache_data.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine, text

from src.config import normalize_database_url

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_DB_URL = "postgresql+psycopg2://analyst:change_me@localhost:5432/capstone"


@st.cache_resource
def get_engine() -> Engine:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        try:
            db_url = st.secrets.get("DATABASE_URL")
        except Exception:
            db_url = None
    return create_engine(
        normalize_database_url(db_url or DEFAULT_DB_URL),
        future=True,
        pool_pre_ping=True,
    )


def _query(sql: str, params: dict | None = None) -> pd.DataFrame:
    engine = get_engine()
    with engine.connect() as conn:
        return pd.read_sql_query(text(sql), conn, params=params or {})


@st.cache_data(ttl=600)
def get_cities() -> pd.DataFrame:
    return _query(
        """
        SELECT city_id, city_name, state_name, latitude, longitude, elevation_m
        FROM dim_city
        ORDER BY city_name
        """
    )


@st.cache_data(ttl=600)
def get_year_bounds() -> tuple[int, int]:
    df = _query("SELECT MIN(year) AS min_yr, MAX(year) AS max_yr FROM dim_date")
    if df.empty or pd.isna(df.loc[0, "min_yr"]):
        return 2015, 2025
    return int(df.loc[0, "min_yr"]), int(df.loc[0, "max_yr"])


@st.cache_data(ttl=600)
def get_overview_kpis(cities: tuple[str, ...], start_year: int, end_year: int) -> dict:
    params = {"cities": list(cities), "start_year": start_year, "end_year": end_year}
    hottest = _query(
        """
        SELECT c.city_name, w.date_key, w.temp_max_c
        FROM fact_weather_daily w
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year BETWEEN :start_year AND :end_year
          AND w.temp_max_c IS NOT NULL
        ORDER BY w.temp_max_c DESC, w.date_key ASC
        LIMIT 1
        """,
        params,
    )
    heatwaves = _query(
        """
        WITH hot AS (
            SELECT w.city_id, w.date_key,
                   w.date_key - (ROW_NUMBER() OVER (PARTITION BY w.city_id ORDER BY w.date_key))::int AS grp
            FROM fact_weather_daily w
            JOIN dim_city c ON c.city_id = w.city_id
            JOIN dim_date d ON d.date_key = w.date_key
            WHERE c.city_name = ANY(:cities)
              AND d.year BETWEEN :start_year AND :end_year
              AND w.temp_max_c >= 30.0
        )
        SELECT COUNT(*) AS hw_count
        FROM (
            SELECT city_id, grp FROM hot GROUP BY city_id, grp HAVING COUNT(*) >= 3
        ) t
        """,
        params,
    )
    pm25_rank = _query(
        """
        SELECT c.city_name, ROUND(AVG(a.pm25_mean)::numeric, 2) AS avg_pm25
        FROM fact_air_daily a
        JOIN dim_city c ON c.city_id = a.city_id
        JOIN dim_date d ON d.date_key = a.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year BETWEEN :start_year AND :end_year
          AND a.pm25_mean IS NOT NULL
        GROUP BY c.city_name
        ORDER BY avg_pm25 ASC
        """,
        params,
    )
    counts = _query(
        """
        SELECT
            (SELECT COUNT(*) FROM fact_weather_daily) AS weather_rows,
            (SELECT COUNT(*) FROM fact_air_hourly) AS air_hourly_rows,
            (SELECT COUNT(*) FROM fact_air_daily) AS air_daily_rows
        """
    )
    return {
        "hottest": hottest.iloc[0].to_dict() if not hottest.empty else None,
        "heatwave_count": int(heatwaves.loc[0, "hw_count"]) if not heatwaves.empty else 0,
        "cleanest": pm25_rank.iloc[0].to_dict() if not pm25_rank.empty else None,
        "most_polluted": pm25_rank.iloc[-1].to_dict() if not pm25_rank.empty else None,
        "counts": counts.iloc[0].to_dict() if not counts.empty else {},
    }


@st.cache_data(ttl=600)
def get_city_map_summary(cities: tuple[str, ...], start_year: int, end_year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT
            c.city_name,
            c.state_name,
            c.latitude,
            c.longitude,
            c.elevation_m,
            ROUND(AVG(w.temp_mean_c)::numeric, 2) AS avg_temp_c,
            COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0) AS hot_days,
            COUNT(*) FILTER (WHERE w.temp_min_c < 0.0) AS frost_days,
            ROUND(AVG(a.pm25_mean)::numeric, 2) AS avg_pm25
        FROM dim_city c
        JOIN fact_weather_daily w ON w.city_id = c.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        LEFT JOIN fact_air_daily a ON a.city_id = w.city_id AND a.date_key = w.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year BETWEEN :start_year AND :end_year
        GROUP BY c.city_name, c.state_name, c.latitude, c.longitude, c.elevation_m
        ORDER BY c.city_name
        """,
        {"cities": list(cities), "start_year": start_year, "end_year": end_year},
    )


@st.cache_data(ttl=600)
def get_hottest_days(cities: tuple[str, ...], start_year: int, end_year: int, limit: int = 20) -> pd.DataFrame:
    return _query(
        """
        SELECT c.city_name, c.state_name, w.date_key, w.temp_max_c, w.temp_mean_c, w.temp_min_c
        FROM fact_weather_daily w
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year BETWEEN :start_year AND :end_year
          AND w.temp_max_c IS NOT NULL
        ORDER BY w.temp_max_c DESC, w.date_key ASC
        LIMIT :limit
        """,
        {"cities": list(cities), "start_year": start_year, "end_year": end_year, "limit": limit},
    )


@st.cache_data(ttl=600)
def get_hot_days_per_summer(cities: tuple[str, ...], start_year: int, end_year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT
            d.year,
            COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0) AS total_hot_days,
            ROUND(COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0)::numeric / NULLIF(COUNT(DISTINCT w.city_id), 0), 2) AS avg_per_city
        FROM fact_weather_daily w
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year BETWEEN :start_year AND :end_year
          AND d.meteorological_season = 'summer'
        GROUP BY d.year
        ORDER BY d.year
        """,
        {"cities": list(cities), "start_year": start_year, "end_year": end_year},
    )


@st.cache_data(ttl=600)
def get_daily_weather_for_city(city_name: str, start_year: int, end_year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT w.date_key, d.year, d.month, d.day_of_year, w.temp_max_c, w.temp_min_c,
               w.temp_mean_c, w.precipitation_mm, w.wind_max_kmh, w.sunshine_hours
        FROM fact_weather_daily w
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE c.city_name = :city_name
          AND d.year BETWEEN :start_year AND :end_year
        ORDER BY w.date_key
        """,
        {"city_name": city_name, "start_year": start_year, "end_year": end_year},
    )


@st.cache_data(ttl=600)
def get_all_cities_daily_avg(year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT w.date_key, d.year, d.month, d.day_of_year,
               ROUND(AVG(w.temp_max_c)::numeric, 2) AS temp_max_c
        FROM fact_weather_daily w
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE d.year = :year
        GROUP BY w.date_key, d.year, d.month, d.day_of_year
        ORDER BY w.date_key
        """,
        {"year": year},
    )


@st.cache_data(ttl=600)
def get_city_month_max_matrix(cities: tuple[str, ...], year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT c.city_name, d.month,
               ROUND(AVG(w.temp_max_c)::numeric, 2) AS avg_max_c
        FROM fact_weather_daily w
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year = :year
        GROUP BY c.city_name, d.month
        ORDER BY c.city_name, d.month
        """,
        {"cities": list(cities), "year": year},
    )


@st.cache_data(ttl=600)
def get_heatwaves(cities: tuple[str, ...], start_year: int, end_year: int, min_days: int = 3) -> pd.DataFrame:
    return _query(
        """
        WITH hot AS (
            SELECT
                w.city_id,
                w.date_key,
                w.temp_max_c,
                w.date_key - (ROW_NUMBER() OVER (PARTITION BY w.city_id ORDER BY w.date_key))::int AS grp
            FROM fact_weather_daily w
            JOIN dim_city c ON c.city_id = w.city_id
            JOIN dim_date d ON d.date_key = w.date_key
            WHERE c.city_name = ANY(:cities)
              AND d.year BETWEEN :start_year AND :end_year
              AND w.temp_max_c >= 30.0
        )
        SELECT
            c.city_name,
            MIN(h.date_key) AS start_date,
            MAX(h.date_key) AS end_date,
            EXTRACT(YEAR FROM MIN(h.date_key))::int AS year,
            COUNT(*) AS length_days,
            MAX(h.temp_max_c) AS peak_temp_c
        FROM hot h
        JOIN dim_city c ON c.city_id = h.city_id
        GROUP BY c.city_name, h.grp
        HAVING COUNT(*) >= :min_days
        ORDER BY start_date DESC, c.city_name
        """,
        {"cities": list(cities), "start_year": start_year, "end_year": end_year, "min_days": min_days},
    )


@st.cache_data(ttl=600)
def get_annual_means_by_city(cities: tuple[str, ...]) -> pd.DataFrame:
    return _query(
        """
        SELECT
            c.city_name,
            d.year,
            ROUND(AVG(w.temp_mean_c)::numeric, 3) AS annual_mean_c
        FROM fact_weather_daily w
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE c.city_name = ANY(:cities)
          AND w.temp_mean_c IS NOT NULL
        GROUP BY c.city_name, d.year
        ORDER BY c.city_name, d.year
        """,
        {"cities": list(cities)},
    )


@st.cache_data(ttl=600)
def get_warming_trends() -> pd.DataFrame:
    return _query(
        """
        WITH annual AS (
            SELECT
                c.city_name,
                d.year::double precision AS year_fraction,
                AVG(w.temp_mean_c)::double precision AS annual_mean_c
            FROM fact_weather_daily w
            JOIN dim_city c ON c.city_id = w.city_id
            JOIN dim_date d ON d.date_key = w.date_key
            WHERE w.temp_mean_c IS NOT NULL
            GROUP BY c.city_name, d.year
        )
        SELECT
            city_name,
            ROUND(REGR_SLOPE(annual_mean_c, year_fraction)::numeric, 4) AS deg_per_year,
            ROUND((REGR_SLOPE(annual_mean_c, year_fraction) * 10)::numeric, 3) AS deg_per_decade,
            ROUND(REGR_R2(annual_mean_c, year_fraction)::numeric, 3) AS r_squared,
            RANK() OVER (ORDER BY REGR_SLOPE(annual_mean_c, year_fraction) DESC) AS warming_rank
        FROM annual
        GROUP BY city_name
        ORDER BY deg_per_decade DESC
        """
    )


@st.cache_data(ttl=600)
def get_decade_half_diff() -> pd.DataFrame:
    return _query(
        """
        SELECT
            c.city_name,
            ROUND(AVG(w.temp_mean_c) FILTER (WHERE d.year BETWEEN 2015 AND 2019)::numeric, 3) AS avg_2015_2019,
            ROUND(AVG(w.temp_mean_c) FILTER (WHERE d.year BETWEEN 2020 AND 2025)::numeric, 3) AS avg_2020_2025,
            ROUND((
                AVG(w.temp_mean_c) FILTER (WHERE d.year BETWEEN 2020 AND 2025)
                - AVG(w.temp_mean_c) FILTER (WHERE d.year BETWEEN 2015 AND 2019)
            )::numeric, 3) AS diff_c
        FROM fact_weather_daily w
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        GROUP BY c.city_name
        ORDER BY diff_c DESC
        """
    )


@st.cache_data(ttl=600)
def get_city_comparison_metrics(cities: tuple[str, ...], start_year: int, end_year: int) -> pd.DataFrame:
    return _query(
        """
        WITH m AS (
            SELECT
                c.city_name,
                COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0)::double precision
                    / NULLIF(COUNT(DISTINCT d.year), 0) AS hot_days_yr,
                COUNT(*) FILTER (WHERE w.temp_max_c >= 25.0)::double precision
                    / NULLIF(COUNT(DISTINCT d.year), 0) AS summer_days_yr,
                COUNT(*) FILTER (WHERE w.temp_min_c < 0.0)::double precision
                    / NULLIF(COUNT(DISTINCT d.year), 0) AS frost_days_yr,
                SUM(w.precipitation_mm)::double precision
                    / NULLIF(COUNT(DISTINCT d.year), 0) AS rain_mm_yr,
                SUM(w.sunshine_hours)::double precision
                    / NULLIF(COUNT(DISTINCT d.year), 0) AS sunshine_hrs_yr,
                AVG(w.temp_max_c - w.temp_min_c)::double precision AS diurnal_range_c,
                AVG(a.pm25_mean)::double precision AS avg_pm25
            FROM dim_city c
            JOIN fact_weather_daily w ON w.city_id = c.city_id
            JOIN dim_date d ON d.date_key = w.date_key
            LEFT JOIN fact_air_daily a ON a.city_id = w.city_id AND a.date_key = w.date_key
            WHERE c.city_name = ANY(:cities)
              AND d.year BETWEEN :start_year AND :end_year
            GROUP BY c.city_name
        ),
        s AS (
            SELECT
                AVG(hot_days_yr) AS mu_hot, STDDEV_POP(hot_days_yr) AS sd_hot,
                AVG(avg_pm25) AS mu_pm, STDDEV_POP(avg_pm25) AS sd_pm
            FROM m
        )
        SELECT
            m.city_name,
            ROUND(m.hot_days_yr::numeric, 1) AS hot_days_yr,
            ROUND(m.summer_days_yr::numeric, 1) AS summer_days_yr,
            ROUND(m.frost_days_yr::numeric, 1) AS frost_days_yr,
            ROUND(m.rain_mm_yr::numeric, 1) AS rain_mm_yr,
            ROUND(m.sunshine_hrs_yr::numeric, 1) AS sunshine_hrs_yr,
            ROUND(m.diurnal_range_c::numeric, 2) AS diurnal_range_c,
            ROUND(m.avg_pm25::numeric, 2) AS avg_pm25,
            ROUND(((m.hot_days_yr - s.mu_hot) / NULLIF(s.sd_hot, 0))::numeric, 3) AS z_hot,
            ROUND(((m.avg_pm25 - s.mu_pm) / NULLIF(s.sd_pm, 0))::numeric, 3) AS z_pm25,
            ROUND((
                (COALESCE((m.hot_days_yr - s.mu_hot) / NULLIF(s.sd_hot, 0), 0)
                 + COALESCE((m.avg_pm25 - s.mu_pm) / NULLIF(s.sd_pm, 0), 0)) / 2.0
            )::numeric, 3) AS combined_burden
        FROM m CROSS JOIN s
        ORDER BY combined_burden DESC
        """,
        {"cities": list(cities), "start_year": start_year, "end_year": end_year},
    )


@st.cache_data(ttl=600)
def get_monthly_climate(city_name: str, start_year: int, end_year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT
            d.month,
            ROUND(AVG(w.temp_max_c)::numeric, 2) AS avg_max_c,
            ROUND(AVG(w.temp_min_c)::numeric, 2) AS avg_min_c,
            ROUND(AVG(w.temp_mean_c)::numeric, 2) AS avg_mean_c,
            ROUND((SUM(w.precipitation_mm) / NULLIF(COUNT(DISTINCT d.year), 0))::numeric, 1) AS avg_monthly_rain_mm,
            ROUND((SUM(w.sunshine_hours) / NULLIF(COUNT(DISTINCT d.year), 0))::numeric, 1) AS avg_monthly_sunshine_h
        FROM fact_weather_daily w
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE c.city_name = :city_name
          AND d.year BETWEEN :start_year AND :end_year
        GROUP BY d.month
        ORDER BY d.month
        """,
        {"city_name": city_name, "start_year": start_year, "end_year": end_year},
    )


@st.cache_data(ttl=600)
def get_air_daily_series(cities: tuple[str, ...], start_year: int, end_year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT c.city_name, a.date_key, d.year, a.pm10_mean, a.pm25_mean, a.no2_mean, a.o3_max8h, a.hours_present
        FROM fact_air_daily a
        JOIN dim_city c ON c.city_id = a.city_id
        JOIN dim_date d ON d.date_key = a.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year BETWEEN :start_year AND :end_year
        ORDER BY a.date_key, c.city_name
        """,
        {"cities": list(cities), "start_year": start_year, "end_year": end_year},
    )


@st.cache_data(ttl=600)
def get_pm25_exceedances(cities: tuple[str, ...], start_year: int, end_year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT
            c.city_name,
            d.year,
            COUNT(*) FILTER (WHERE a.pm25_mean > 15.0) AS exceedance_days,
            COUNT(*) FILTER (WHERE a.pm25_mean IS NOT NULL) AS valid_days
        FROM fact_air_daily a
        JOIN dim_city c ON c.city_id = a.city_id
        JOIN dim_date d ON d.date_key = a.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year BETWEEN :start_year AND :end_year
        GROUP BY c.city_name, d.year
        ORDER BY d.year, exceedance_days DESC
        """,
        {"cities": list(cities), "start_year": start_year, "end_year": end_year},
    )


@st.cache_data(ttl=600)
def get_weather_pollution_joined(cities: tuple[str, ...], start_year: int, end_year: int) -> pd.DataFrame:
    return _query(
        """
        SELECT
            c.city_name,
            w.date_key,
            d.year,
            w.temp_max_c,
            w.precipitation_mm,
            w.wind_max_kmh,
            a.pm10_mean,
            a.pm25_mean,
            a.no2_mean,
            a.o3_max8h
        FROM fact_weather_daily w
        JOIN fact_air_daily a ON a.city_id = w.city_id AND a.date_key = w.date_key
        JOIN dim_city c ON c.city_id = w.city_id
        JOIN dim_date d ON d.date_key = w.date_key
        WHERE c.city_name = ANY(:cities)
          AND d.year BETWEEN :start_year AND :end_year
        ORDER BY w.date_key
        """,
        {"cities": list(cities), "start_year": start_year, "end_year": end_year},
    )


@st.cache_data(ttl=600)
def get_wind_rain_corr() -> pd.DataFrame:
    return _query(
        """
        SELECT
            c.city_name,
            ROUND(CORR(w.wind_max_kmh::double precision, a.pm10_mean::double precision)::numeric, 3) AS corr_wind_pm10,
            ROUND(AVG(a.pm10_mean) FILTER (WHERE w.precipitation_mm > 1.0)::numeric, 2) AS pm10_rain_day,
            ROUND(AVG(a.pm10_mean) FILTER (WHERE w.precipitation_mm <= 1.0)::numeric, 2) AS pm10_dry_day
        FROM fact_weather_daily w
        JOIN fact_air_daily a ON a.city_id = w.city_id AND a.date_key = w.date_key
        JOIN dim_city c ON c.city_id = w.city_id
        WHERE a.pm10_mean IS NOT NULL
        GROUP BY c.city_name
        ORDER BY corr_wind_pm10 ASC
        """
    )


@st.cache_data(ttl=600)
def get_ozone_hot_vs_cool() -> pd.DataFrame:
    return _query(
        """
        SELECT
            c.city_name,
            ROUND(AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c >= 30.0)::numeric, 2) AS o3_hot_ge30,
            ROUND(AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c < 25.0)::numeric, 2) AS o3_cool_lt25
        FROM fact_weather_daily w
        JOIN fact_air_daily a ON a.city_id = w.city_id AND a.date_key = w.date_key
        JOIN dim_city c ON c.city_id = w.city_id
        GROUP BY c.city_name
        ORDER BY (AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c >= 30.0) - AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c < 25.0)) DESC NULLS LAST
        """
    )


@st.cache_data(ttl=300)
def get_etl_run_log() -> pd.DataFrame:
    return _query(
        """
        SELECT run_id, pipeline_step, started_at, finished_at, status,
               rows_extracted, rows_loaded, watermark, error_message
        FROM etl_run_log
        ORDER BY started_at DESC
        LIMIT 100
        """
    )


@st.cache_data(ttl=300)
def get_dq_results() -> pd.DataFrame:
    return _query(
        """
        SELECT check_id, run_id, rule_name, table_name, severity, passed, failed_rows, checked_at
        FROM dq_results
        ORDER BY checked_at DESC, severity ASC, rule_name ASC
        LIMIT 200
        """
    )


@st.cache_data(ttl=600)
def get_aq_completeness() -> pd.DataFrame:
    return _query(
        """
        WITH bounds AS (
            SELECT
                MIN((ts_utc AT TIME ZONE 'UTC')::date) AS min_dt,
                MAX((ts_utc AT TIME ZONE 'UTC')::date) AS max_dt
            FROM fact_air_hourly
        ),
        expected AS (
            SELECT c.city_id, c.city_name, d.year, d.month, COUNT(*) * 24 AS expected_hours
            FROM dim_city c
            CROSS JOIN dim_date d
            CROSS JOIN bounds b
            WHERE b.min_dt IS NOT NULL AND d.date_key BETWEEN b.min_dt AND b.max_dt
            GROUP BY c.city_id, c.city_name, d.year, d.month
        ),
        actual AS (
            SELECT
                city_id,
                EXTRACT(YEAR FROM (ts_utc AT TIME ZONE 'UTC'))::int AS year,
                EXTRACT(MONTH FROM (ts_utc AT TIME ZONE 'UTC'))::int AS month,
                COUNT(*) AS actual_hours
            FROM fact_air_hourly
            GROUP BY city_id, 2, 3
        )
        SELECT
            e.city_name,
            e.year,
            e.month,
            COALESCE(a.actual_hours, 0) AS actual_hours,
            e.expected_hours,
            ROUND(100.0 * COALESCE(a.actual_hours, 0) / NULLIF(e.expected_hours, 0), 2) AS completeness_pct
        FROM expected e
        LEFT JOIN actual a ON a.city_id = e.city_id AND a.year = e.year AND a.month = e.month
        ORDER BY e.year, e.month, e.city_name
        """
    )
