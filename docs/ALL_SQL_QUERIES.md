# All SQL Queries — Climate and Air Quality Germany

Consolidated reference document containing all DDL, index/materialized-view definitions, and all 16 analytical SQL queries used in this project.

## Schema & Audit Tables (`sql/01_schema.sql`)
- `dim_city` — 16 German federal state capitals with coordinates & elevation
- `dim_date` — Calendar dates (2015–2025) with meteorological season
- `fact_weather_daily` — Daily weather observations (UTC)
- `fact_air_hourly` — Hourly air quality observations (UTC)
- `fact_air_daily` — Daily air quality mart derived strictly in SQL (≥18/24h rule)
- `etl_run_log` — Pipeline step execution history
- `dq_results` — 14 data-quality rule outcomes per run

## Performance Indexes & Materialized View (`sql/02_indexes.sql`)
- `idx_weather_date_city` on `fact_weather_daily (date_key, city_id)`
- `idx_weather_hot_days` partial index `WHERE temp_max_c >= 30.0`
- `idx_dim_date_year_month` on `dim_date (year, month)`
- `idx_air_hourly_city_ts_o3` covering index including pollutants
- `idx_air_daily_date_city` on `fact_air_daily (date_key, city_id)`
- `idx_dq_results_run_id` and `idx_etl_run_log_started`
- `mv_o3_daily_max8h` unique-indexed materialized view for Query 11 / 16

## Analytical Queries Index (`sql/03_analysis_queries.sql`)
| # | Query Topic | Key SQL Technique |
| :--- | :--- | :--- |
| Q1 | Per city & year summary (avg temp, hot/summer/frost days, rain) | Conditional `COUNT(*) FILTER` |
| Q2 | Top 20 hottest days | `ORDER BY ... DESC LIMIT 20` |
| Q3 | Decade-half shift (2015–2019 vs 2020–2025) | `AVG(...) FILTER (WHERE ...)` |
| Q4 | Hot days per summer across all cities | Season filter + aggregation |
| Q5 | Monthly climate table for one city | `GROUP BY month` + annual mean |
| Q6 | Largest average daily temperature range | `AVG(temp_max_c - temp_min_c)` |
| Q7 | Heatwave calendar (≥3 consecutive days ≥30 °C) | Gaps-and-islands (`ROW_NUMBER`) |
| Q8 | Longest heatwave per year & frequent cities | `DENSE_RANK() OVER` |
| Q9 | Warming trend (°C/year, °C/decade, R²) | `REGR_SLOPE`, `REGR_R2`, `RANK` |
| Q10 | Daily PM2.5 > 15 µg/m³ WHO exceedance count | `COUNT(*) FILTER` |
| Q11 | Rolling 8-hour ozone mean → daily max (`o3_max8h`) | `ROWS BETWEEN 7 PRECEDING AND CURRENT ROW` |
| Q12 | Wind–PM10 correlation & rain vs dry day PM10 | `CORR`, conditional `AVG` |
| Q13 | Hot day (≥30 °C) vs cool day (<25 °C) ozone | `AVG(...) FILTER` |
| Q14 | Combined burden ranking (z-scores: hot days + PM2.5) | `STDDEV_POP`, window `RANK` |
| Q15 | Air quality hourly completeness % per city & month | `CROSS JOIN` + `LEFT JOIN` |
| Q16 | `EXPLAIN ANALYZE` before vs after `mv_o3_daily_max8h` | Execution plan proof |

See [sql/01_schema.sql](../sql/01_schema.sql), [sql/02_indexes.sql](../sql/02_indexes.sql), and [sql/03_analysis_queries.sql](../sql/03_analysis_queries.sql) for the exact executable SQL scripts.
