-- =====================================================================
-- 01_schema.sql
-- Star schema + shared ETL & DQ audit tables for Project 6:
-- Climate and Air Quality Germany (16 State Capitals, Open-Meteo)
-- =====================================================================

-- Dimension: German federal state capitals
CREATE TABLE IF NOT EXISTS dim_city (
    city_id     SMALLINT PRIMARY KEY,
    city_name   VARCHAR(60) UNIQUE NOT NULL,
    state_name  VARCHAR(60) NOT NULL,
    latitude    NUMERIC(8,5) NOT NULL,
    longitude   NUMERIC(8,5) NOT NULL,
    elevation_m NUMERIC(6,1) NULL
);

-- Dimension: Calendar date with meteorological season
CREATE TABLE IF NOT EXISTS dim_date (
    date_key              DATE PRIMARY KEY,
    year                  SMALLINT NOT NULL,
    month                 SMALLINT NOT NULL CHECK (month BETWEEN 1 AND 12),
    day_of_year           SMALLINT NOT NULL CHECK (day_of_year BETWEEN 1 AND 366),
    meteorological_season VARCHAR(10) NOT NULL
        CHECK (meteorological_season IN ('winter', 'spring', 'summer', 'autumn'))
);

-- Fact: Daily weather observations (UTC) from Open-Meteo Archive API
CREATE TABLE IF NOT EXISTS fact_weather_daily (
    city_id          SMALLINT NOT NULL REFERENCES dim_city(city_id),
    date_key         DATE NOT NULL REFERENCES dim_date(date_key),
    temp_max_c       NUMERIC(5,2) NULL,
    temp_min_c       NUMERIC(5,2) NULL,
    temp_mean_c      NUMERIC(5,2) NULL,
    precipitation_mm NUMERIC(6,2) NULL,
    wind_max_kmh     NUMERIC(5,1) NULL,
    sunshine_hours   NUMERIC(5,2) NULL,
    PRIMARY KEY (city_id, date_key)
);

-- Fact: Hourly air quality observations (UTC) from Open-Meteo Air Quality API
CREATE TABLE IF NOT EXISTS fact_air_hourly (
    city_id    SMALLINT NOT NULL REFERENCES dim_city(city_id),
    ts_utc     TIMESTAMPTZ NOT NULL,
    pm10_ugm3  NUMERIC(7,2) NULL,
    pm25_ugm3  NUMERIC(7,2) NULL,
    no2_ugm3   NUMERIC(7,2) NULL,
    o3_ugm3    NUMERIC(7,2) NULL,
    PRIMARY KEY (city_id, ts_utc)
);

-- Derived Fact: Daily air quality aggregated from fact_air_hourly in SQL
-- Daily means are populated only when at least 18 of 24 hourly readings exist.
CREATE TABLE IF NOT EXISTS fact_air_daily (
    city_id       SMALLINT NOT NULL REFERENCES dim_city(city_id),
    date_key      DATE NOT NULL REFERENCES dim_date(date_key),
    pm10_mean     NUMERIC(7,2) NULL,
    pm25_mean     NUMERIC(7,2) NULL,
    no2_mean      NUMERIC(7,2) NULL,
    o3_max8h      NUMERIC(7,2) NULL,
    hours_present SMALLINT NOT NULL CHECK (hours_present BETWEEN 0 AND 24),
    PRIMARY KEY (city_id, date_key)
);

-- Shared Table: Pipeline execution run log
CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pipeline_step  VARCHAR(100) NOT NULL,
    started_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at    TIMESTAMPTZ,
    status         VARCHAR(20) NOT NULL CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED')),
    rows_extracted INT,
    rows_loaded    INT,
    watermark      TEXT,
    error_message  TEXT
);

-- Shared Table: Data-quality check outcomes
CREATE TABLE IF NOT EXISTS dq_results (
    check_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id      BIGINT REFERENCES etl_run_log(run_id),
    rule_name   VARCHAR(150) NOT NULL,
    table_name  VARCHAR(100) NOT NULL,
    severity    VARCHAR(10) NOT NULL CHECK (severity IN ('ERROR', 'WARN')),
    passed      BOOLEAN NOT NULL,
    failed_rows INT NOT NULL DEFAULT 0,
    checked_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
