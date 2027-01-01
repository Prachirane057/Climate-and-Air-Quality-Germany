-- =====================================================================
-- 03_analysis_queries.sql
-- All 16 analytical SQL queries for Project 6:
-- Climate and Air Quality Germany (16 State Capitals, 2015-2025)
-- =====================================================================

-- ---------------------------------------------------------------------
-- Q1. Per city and year: average temperature, hot days (max >= 30),
--     summer days (max >= 25), frost days (min < 0), and total rain.
-- ---------------------------------------------------------------------
SELECT
    c.city_name,
    d.year,
    ROUND(AVG(w.temp_mean_c)::numeric, 2) AS avg_temp_c,
    COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0) AS hot_days,
    COUNT(*) FILTER (WHERE w.temp_max_c >= 25.0) AS summer_days,
    COUNT(*) FILTER (WHERE w.temp_min_c < 0.0)   AS frost_days,
    ROUND(SUM(w.precipitation_mm)::numeric, 1)   AS total_rain_mm,
    ROUND(SUM(w.sunshine_hours)::numeric, 1)     AS total_sunshine_hours
FROM fact_weather_daily w
JOIN dim_city c ON c.city_id = w.city_id
JOIN dim_date d ON d.date_key = w.date_key
GROUP BY c.city_name, d.year
ORDER BY c.city_name, d.year;


-- ---------------------------------------------------------------------
-- Q2. The 20 hottest days in the dataset, with city and date.
-- ---------------------------------------------------------------------
SELECT
    c.city_name,
    c.state_name,
    w.date_key,
    w.temp_max_c,
    w.temp_mean_c,
    w.temp_min_c
FROM fact_weather_daily w
JOIN dim_city c ON c.city_id = w.city_id
WHERE w.temp_max_c IS NOT NULL
ORDER BY w.temp_max_c DESC, w.date_key ASC
LIMIT 20;


-- ---------------------------------------------------------------------
-- Q3. Average temperature per decade-half (2015-2019 vs 2020-2025)
--     per city and the difference.
-- ---------------------------------------------------------------------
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
ORDER BY diff_c DESC;


-- ---------------------------------------------------------------------
-- Q4. Hot days per summer: which year had the most hot days in total?
-- ---------------------------------------------------------------------
SELECT
    d.year,
    COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0) AS total_hot_days_all_cities,
    ROUND(COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0)::numeric / COUNT(DISTINCT w.city_id), 2) AS avg_hot_days_per_city
FROM fact_weather_daily w
JOIN dim_date d ON d.date_key = w.date_key
WHERE d.meteorological_season = 'summer'
GROUP BY d.year
ORDER BY total_hot_days_all_cities DESC;


-- ---------------------------------------------------------------------
-- Q5. Monthly climate table (average max, min, rain) for one city
--     (example: Berlin; replace parameter as needed).
-- ---------------------------------------------------------------------
SELECT
    c.city_name,
    d.month,
    ROUND(AVG(w.temp_max_c)::numeric, 2)       AS avg_max_c,
    ROUND(AVG(w.temp_min_c)::numeric, 2)       AS avg_min_c,
    ROUND(AVG(w.temp_mean_c)::numeric, 2)      AS avg_mean_c,
    ROUND(AVG(w.precipitation_mm)::numeric, 2) AS avg_daily_rain_mm,
    ROUND((SUM(w.precipitation_mm) / NULLIF(COUNT(DISTINCT d.year), 0))::numeric, 1) AS avg_monthly_rain_mm
FROM fact_weather_daily w
JOIN dim_city c ON c.city_id = w.city_id
JOIN dim_date d ON d.date_key = w.date_key
WHERE c.city_name = 'Berlin'
GROUP BY c.city_name, d.month
ORDER BY d.month;


-- ---------------------------------------------------------------------
-- Q6. Which city has the largest daily temperature range on average?
-- ---------------------------------------------------------------------
SELECT
    c.city_name,
    ROUND(AVG(w.temp_max_c - w.temp_min_c)::numeric, 2) AS avg_diurnal_range_c,
    ROUND(MAX(w.temp_max_c - w.temp_min_c)::numeric, 2) AS max_diurnal_range_c
FROM fact_weather_daily w
JOIN dim_city c ON c.city_id = w.city_id
WHERE w.temp_max_c IS NOT NULL AND w.temp_min_c IS NOT NULL
GROUP BY c.city_name
ORDER BY avg_diurnal_range_c DESC;


-- ---------------------------------------------------------------------
-- Q7. Heatwave Calendar (gaps-and-islands):
--     Run of >= 3 consecutive days with temp_max_c >= 30.0 per city.
-- ---------------------------------------------------------------------
WITH hot AS (
    SELECT
        city_id,
        date_key,
        temp_max_c,
        date_key - (ROW_NUMBER() OVER (PARTITION BY city_id ORDER BY date_key))::int AS grp_id
    FROM fact_weather_daily
    WHERE temp_max_c >= 30.0
),
islands AS (
    SELECT
        city_id,
        MIN(date_key) AS start_date,
        MAX(date_key) AS end_date,
        COUNT(*) AS length_days,
        MAX(temp_max_c) AS peak_temp_c
    FROM hot
    GROUP BY city_id, grp_id
    HAVING COUNT(*) >= 3
)
SELECT
    c.city_name,
    i.start_date,
    i.end_date,
    EXTRACT(YEAR FROM i.start_date)::int AS year,
    i.length_days,
    i.peak_temp_c
FROM islands i
JOIN dim_city c ON c.city_id = i.city_id
ORDER BY i.start_date, c.city_name;


-- ---------------------------------------------------------------------
-- Q8. Longest heatwave in each year across all cities;
--     which cities appear most often?
-- ---------------------------------------------------------------------
WITH hot AS (
    SELECT
        city_id,
        date_key,
        temp_max_c,
        date_key - (ROW_NUMBER() OVER (PARTITION BY city_id ORDER BY date_key))::int AS grp_id
    FROM fact_weather_daily
    WHERE temp_max_c >= 30.0
),
heatwaves AS (
    SELECT
        city_id,
        EXTRACT(YEAR FROM MIN(date_key))::int AS year,
        MIN(date_key) AS start_date,
        MAX(date_key) AS end_date,
        COUNT(*) AS length_days,
        MAX(temp_max_c) AS peak_temp_c
    FROM hot
    GROUP BY city_id, grp_id
    HAVING COUNT(*) >= 3
),
ranked AS (
    SELECT
        h.*,
        c.city_name,
        DENSE_RANK() OVER (PARTITION BY h.year ORDER BY h.length_days DESC, h.peak_temp_c DESC) AS rnk
    FROM heatwaves h
    JOIN dim_city c ON c.city_id = h.city_id
)
SELECT year, city_name, start_date, end_date, length_days, peak_temp_c
FROM ranked
WHERE rnk = 1
ORDER BY year, city_name;


-- ---------------------------------------------------------------------
-- Q9. Warming trend per city: REGR_SLOPE(temp_mean_c, year_fraction)
--     of the annual mean per city -> degrees/year and degrees/decade.
--
--     NOTE (Why 11 years is too short for a climate claim):
--     Climate normals require at least 30 years (WMO standard) to filter
--     out natural multi-year variability such as North Atlantic
--     Oscillation shifts and individual extreme summers. An 11-year
--     window (2015-2025) captures observed short-term warming inside
--     this sample but is strongly sensitive to endpoint years and cannot
--     alone establish long-term anthropogenic climate change rates.
-- ---------------------------------------------------------------------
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
    ROUND(REGR_SLOPE(annual_mean_c, year_fraction)::numeric, 4)        AS deg_per_year,
    ROUND((REGR_SLOPE(annual_mean_c, year_fraction) * 10)::numeric, 3) AS deg_per_decade,
    ROUND(REGR_R2(annual_mean_c, year_fraction)::numeric, 3)           AS r_squared,
    RANK() OVER (ORDER BY REGR_SLOPE(annual_mean_c, year_fraction) DESC) AS warming_rank
FROM annual
GROUP BY city_name
ORDER BY deg_per_decade DESC;


-- ---------------------------------------------------------------------
-- Q10. Daily PM2.5 mean above 15 ug/m3 (WHO 24-hour guideline):
--      number of exceedance days per city and year.
-- ---------------------------------------------------------------------
SELECT
    c.city_name,
    d.year,
    COUNT(*) FILTER (WHERE a.pm25_mean > 15.0) AS pm25_exceedance_days,
    COUNT(*) FILTER (WHERE a.pm25_mean IS NOT NULL) AS valid_days,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE a.pm25_mean > 15.0)
        / NULLIF(COUNT(*) FILTER (WHERE a.pm25_mean IS NOT NULL), 0),
        1
    ) AS exceedance_pct
FROM fact_air_daily a
JOIN dim_city c ON c.city_id = a.city_id
JOIN dim_date d ON d.date_key = a.date_key
GROUP BY c.city_name, d.year
ORDER BY d.year, pm25_exceedance_days DESC;


-- ---------------------------------------------------------------------
-- Q11. Rolling 8-hour ozone mean per city using window function,
--      then daily maximum (o3_max8h).
-- ---------------------------------------------------------------------
WITH rolling AS (
    SELECT
        city_id,
        (ts_utc AT TIME ZONE 'UTC')::date AS date_key,
        ts_utc,
        o3_ugm3,
        AVG(o3_ugm3) OVER (
            PARTITION BY city_id
            ORDER BY ts_utc
            ROWS BETWEEN 7 PRECEDING AND CURRENT ROW
        ) AS o3_roll8h
    FROM fact_air_hourly
    WHERE o3_ugm3 IS NOT NULL
)
SELECT
    c.city_name,
    r.date_key,
    ROUND(MAX(r.o3_roll8h)::numeric, 2) AS o3_max8h
FROM rolling r
JOIN dim_city c ON c.city_id = r.city_id
GROUP BY c.city_name, r.date_key
ORDER BY c.city_name, r.date_key;


-- ---------------------------------------------------------------------
-- Q12. CORR between wind speed and PM10 per city;
--      rain days (> 1 mm) vs dry days (<= 1 mm) average PM10.
-- ---------------------------------------------------------------------
SELECT
    c.city_name,
    ROUND(CORR(w.wind_max_kmh::double precision, a.pm10_mean::double precision)::numeric, 3) AS corr_wind_pm10,
    ROUND(AVG(a.pm10_mean) FILTER (WHERE w.precipitation_mm > 1.0)::numeric, 2) AS pm10_rain_day_avg,
    ROUND(AVG(a.pm10_mean) FILTER (WHERE w.precipitation_mm <= 1.0)::numeric, 2) AS pm10_dry_day_avg,
    ROUND(
        (AVG(a.pm10_mean) FILTER (WHERE w.precipitation_mm <= 1.0)
         - AVG(a.pm10_mean) FILTER (WHERE w.precipitation_mm > 1.0))::numeric,
        2
    ) AS dry_minus_rain_ugm3
FROM fact_weather_daily w
JOIN fact_air_daily a
  ON a.city_id = w.city_id AND a.date_key = w.date_key
JOIN dim_city c ON c.city_id = w.city_id
WHERE a.pm10_mean IS NOT NULL
GROUP BY c.city_name
ORDER BY corr_wind_pm10 ASC;


-- ---------------------------------------------------------------------
-- Q13. Do hot days have more ozone?
--      Average o3_max8h on days with temp_max_c >= 30 vs < 25, per city.
-- ---------------------------------------------------------------------
SELECT
    c.city_name,
    ROUND(AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c >= 30.0)::numeric, 2) AS o3_hot_days_ge30,
    ROUND(AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c < 25.0)::numeric, 2)  AS o3_cool_days_lt25,
    ROUND(
        (AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c >= 30.0)
         - AVG(a.o3_max8h) FILTER (WHERE w.temp_max_c < 25.0))::numeric,
        2
    ) AS o3_delta_ugm3,
    COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0 AND a.o3_max8h IS NOT NULL) AS hot_day_count
FROM fact_weather_daily w
JOIN fact_air_daily a
  ON a.city_id = w.city_id AND a.date_key = w.date_key
JOIN dim_city c ON c.city_id = w.city_id
GROUP BY c.city_name
ORDER BY o3_delta_ugm3 DESC NULLS LAST;


-- ---------------------------------------------------------------------
-- Q14. Rank cities by combined burden:
--      z-scores of hot days per year and average PM2.5, averaged.
-- ---------------------------------------------------------------------
WITH city_metrics AS (
    SELECT
        c.city_id,
        c.city_name,
        COUNT(*) FILTER (WHERE w.temp_max_c >= 30.0)::double precision
            / NULLIF(COUNT(DISTINCT d.year), 0) AS hot_days_per_year,
        AVG(a.pm25_mean)::double precision AS avg_pm25
    FROM dim_city c
    JOIN fact_weather_daily w ON w.city_id = c.city_id
    JOIN dim_date d ON d.date_key = w.date_key
    LEFT JOIN fact_air_daily a
      ON a.city_id = w.city_id AND a.date_key = w.date_key
    GROUP BY c.city_id, c.city_name
),
stats AS (
    SELECT
        AVG(hot_days_per_year) AS mu_hot,
        STDDEV_POP(hot_days_per_year) AS sd_hot,
        AVG(avg_pm25) AS mu_pm25,
        STDDEV_POP(avg_pm25) AS sd_pm25
    FROM city_metrics
)
SELECT
    m.city_name,
    ROUND(m.hot_days_per_year::numeric, 2) AS hot_days_per_year,
    ROUND(m.avg_pm25::numeric, 2) AS avg_pm25_ugm3,
    ROUND(((m.hot_days_per_year - s.mu_hot) / NULLIF(s.sd_hot, 0))::numeric, 3) AS z_hot_days,
    ROUND(((m.avg_pm25 - s.mu_pm25) / NULLIF(s.sd_pm25, 0))::numeric, 3) AS z_pm25,
    ROUND((
        ((m.hot_days_per_year - s.mu_hot) / NULLIF(s.sd_hot, 0)
         + (m.avg_pm25 - s.mu_pm25) / NULLIF(s.sd_pm25, 0)) / 2.0
    )::numeric, 3) AS combined_burden_score,
    RANK() OVER (
        ORDER BY (
            (m.hot_days_per_year - s.mu_hot) / NULLIF(s.sd_hot, 0)
            + (m.avg_pm25 - s.mu_pm25) / NULLIF(s.sd_pm25, 0)
        ) / 2.0 DESC
    ) AS burden_rank
FROM city_metrics m
CROSS JOIN stats s
ORDER BY burden_rank;


-- ---------------------------------------------------------------------
-- Q15. Data completeness: percentage of hours present per city & month
--      for air quality.
-- ---------------------------------------------------------------------
WITH monthly_expected AS (
    SELECT
        c.city_id,
        c.city_name,
        d.year,
        d.month,
        COUNT(*) * 24 AS expected_hours
    FROM dim_city c
    CROSS JOIN dim_date d
    WHERE d.date_key >= (SELECT MIN((ts_utc AT TIME ZONE 'UTC')::date) FROM fact_air_hourly)
      AND d.date_key <= (SELECT MAX((ts_utc AT TIME ZONE 'UTC')::date) FROM fact_air_hourly)
    GROUP BY c.city_id, c.city_name, d.year, d.month
),
monthly_actual AS (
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
FROM monthly_expected e
LEFT JOIN monthly_actual a
  ON a.city_id = e.city_id AND a.year = e.year AND a.month = e.month
ORDER BY e.year, e.month, e.city_name;


-- ---------------------------------------------------------------------
-- Q16. EXPLAIN ANALYZE comparison on Query 11 (raw window vs materialized view).
--      Run both statements and record execution times in docs/explain_analyze.md
-- ---------------------------------------------------------------------
-- BEFORE (raw window query over fact_air_hourly):
EXPLAIN ANALYZE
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
SELECT city_id, date_key, ROUND(MAX(o3_roll8h)::numeric, 2) AS o3_max8h
FROM rolling
GROUP BY city_id, date_key;

-- AFTER (pre-computed indexed materialized view):
EXPLAIN ANALYZE
SELECT city_id, date_key, o3_max8h
FROM mv_o3_daily_max8h;
