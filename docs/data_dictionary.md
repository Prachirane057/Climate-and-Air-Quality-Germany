# Data Dictionary — Climate & Air Quality Germany

All timestamps are stored in **UTC**. Source: **Open-Meteo.com** (CC BY 4.0).

## 1. `dim_city`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `city_id` | `SMALLINT` | PRIMARY KEY | Surrogate key (1–16) |
| `city_name` | `VARCHAR(60)` | UNIQUE, NOT NULL | German state capital name |
| `state_name` | `VARCHAR(60)` | NOT NULL | Federal state (*Bundesland*) |
| `latitude` | `NUMERIC(8,5)` | NOT NULL | WGS84 latitude |
| `longitude` | `NUMERIC(8,5)` | NOT NULL | WGS84 longitude |
| `elevation_m` | `NUMERIC(6,1)` | NULLABLE | Elevation (m) returned by Open-Meteo API |

## 2. `dim_date`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `date_key` | `DATE` | PRIMARY KEY | Calendar date |
| `year` | `SMALLINT` | NOT NULL | Calendar year (2015–2025) |
| `month` | `SMALLINT` | NOT NULL, CHECK 1–12 | Calendar month |
| `day_of_year` | `SMALLINT` | NOT NULL, CHECK 1–366 | Ordinal day of year |
| `meteorological_season` | `VARCHAR(10)` | NOT NULL, CHECK enum | `winter` (Dec–Feb), `spring` (Mar–May), `summer` (Jun–Aug), `autumn` (Sep–Nov) |

## 3. `fact_weather_daily`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `city_id` | `SMALLINT` | PK, FK → `dim_city` | City |
| `date_key` | `DATE` | PK, FK → `dim_date` | UTC calendar date |
| `temp_max_c` | `NUMERIC(5,2)` | NULLABLE | Daily maximum 2m air temperature (°C) |
| `temp_min_c` | `NUMERIC(5,2)` | NULLABLE | Daily minimum 2m air temperature (°C) |
| `temp_mean_c` | `NUMERIC(5,2)` | NULLABLE | Daily mean 2m air temperature (°C) |
| `precipitation_mm` | `NUMERIC(6,2)` | NULLABLE | Daily precipitation sum (rain + snow water, mm) |
| `wind_max_kmh` | `NUMERIC(5,1)` | NULLABLE | Maximum 10m wind speed (km/h) |
| `sunshine_hours` | `NUMERIC(5,2)` | NULLABLE | Daily sunshine duration converted from API seconds (`s / 3600`) |

## 4. `fact_air_hourly`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `city_id` | `SMALLINT` | PK, FK → `dim_city` | City |
| `ts_utc` | `TIMESTAMPTZ` | PK | Hour timestamp in UTC |
| `pm10_ugm3` | `NUMERIC(7,2)` | NULLABLE | Particulate matter ≤ 10 µm (µg/m³) |
| `pm25_ugm3` | `NUMERIC(7,2)` | NULLABLE | Particulate matter ≤ 2.5 µm (µg/m³) |
| `no2_ugm3` | `NUMERIC(7,2)` | NULLABLE | Nitrogen dioxide (µg/m³) |
| `o3_ugm3` | `NUMERIC(7,2)` | NULLABLE | Ozone (µg/m³) |

## 5. `fact_air_daily` *(derived strictly in SQL from `fact_air_hourly`)*
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `city_id` | `SMALLINT` | PK, FK → `dim_city` | City |
| `date_key` | `DATE` | PK, FK → `dim_date` | UTC calendar date |
| `pm10_mean` | `NUMERIC(7,2)` | NULLABLE | Daily mean PM10 (µg/m³), only when ≥ 18 of 24 hours exist |
| `pm25_mean` | `NUMERIC(7,2)` | NULLABLE | Daily mean PM2.5 (µg/m³), only when ≥ 18 of 24 hours exist |
| `no2_mean` | `NUMERIC(7,2)` | NULLABLE | Daily mean NO₂ (µg/m³), only when ≥ 18 of 24 hours exist |
| `o3_max8h` | `NUMERIC(7,2)` | NULLABLE | Daily max of 8-hour rolling ozone mean (µg/m³), ≥ 18 hours |
| `hours_present` | `SMALLINT` | NOT NULL, CHECK 0–24 | Number of hourly rows present for the day |

## 6. Shared Audit Tables
- **`etl_run_log`**: `run_id`, `pipeline_step`, `started_at`, `finished_at`, `status`, `rows_extracted`, `rows_loaded`, `watermark`, `error_message`
- **`dq_results`**: `check_id`, `run_id` (FK), `rule_name`, `table_name`, `severity` (`ERROR`/`WARN`), `passed`, `failed_rows`, `checked_at`
