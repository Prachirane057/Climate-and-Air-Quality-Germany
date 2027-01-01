-- =====================================================================
-- 02_indexes.sql
-- Indexes & materialized view to accelerate analytical & app queries
-- =====================================================================

-- Accelerate date-range filters and joins across dim_date -> fact_weather_daily
CREATE INDEX IF NOT EXISTS idx_weather_date_city
    ON fact_weather_daily (date_key, city_id);

-- Accelerate heatwave lookups (temp_max_c >= 30.0)
CREATE INDEX IF NOT EXISTS idx_weather_hot_days
    ON fact_weather_daily (city_id, date_key)
    WHERE temp_max_c >= 30.0;

-- Accelerate annual / seasonal calendar queries
CREATE INDEX IF NOT EXISTS idx_dim_date_year_month
    ON dim_date (year, month);

-- Accelerate hourly ozone rolling window and completeness scans (Query 11 & 15)
CREATE INDEX IF NOT EXISTS idx_air_hourly_city_ts_o3
    ON fact_air_hourly (city_id, ts_utc)
    INCLUDE (o3_ugm3, pm10_ugm3, pm25_ugm3, no2_ugm3);

-- Accelerate daily air quality filters by date range
CREATE INDEX IF NOT EXISTS idx_air_daily_date_city
    ON fact_air_daily (date_key, city_id);

-- Accelerate DQ & run log dashboard queries
CREATE INDEX IF NOT EXISTS idx_dq_results_run_id
    ON dq_results (run_id, checked_at DESC);

CREATE INDEX IF NOT EXISTS idx_etl_run_log_started
    ON etl_run_log (started_at DESC);

-- Materialized view for Query 11 (8-hour rolling ozone -> daily max per city)
-- Proof comparison against raw window query is stored in docs/explain_analyze.md
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_o3_daily_max8h AS
WITH rolling AS (
    SELECT
        city_id,
        (ts_utc AT TIME ZONE 'UTC')::date AS date_key,
        AVG(o3_ugm3) OVER (
            PARTITION BY city_id
            ORDER BY ts_utc
            ROWS BETWEEN 7 PRECEDING AND CURRENT ROW
        ) AS o3_roll8h
    FROM fact_air_hourly
    WHERE o3_ugm3 IS NOT NULL
)
SELECT
    city_id,
    date_key,
    ROUND(MAX(o3_roll8h)::numeric, 2) AS o3_max8h
FROM rolling
GROUP BY city_id, date_key;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_o3_daily_max8h_pk
    ON mv_o3_daily_max8h (city_id, date_key);
