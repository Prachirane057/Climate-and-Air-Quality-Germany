# Entity-Relationship Diagram — Climate & Air Quality Germany

PostgreSQL star schema with hourly and daily fact tables, SQL-derived daily air quality mart, and shared ETL/data-quality audit tables.

```mermaid
erDiagram
    dim_city ||--o{ fact_weather_daily : "city_id"
    dim_date ||--o{ fact_weather_daily : "date_key"
    dim_city ||--o{ fact_air_hourly : "city_id"
    dim_city ||--o{ fact_air_daily : "city_id"
    dim_date ||--o{ fact_air_daily : "date_key"
    etl_run_log ||--o{ dq_results : "run_id"

    dim_city {
        smallint city_id PK
        varchar_60 city_name UK
        varchar_60 state_name
        numeric_8_5 latitude
        numeric_8_5 longitude
        numeric_6_1 elevation_m
    }

    dim_date {
        date date_key PK
        smallint year
        smallint month
        smallint day_of_year
        varchar_10 meteorological_season
    }

    fact_weather_daily {
        smallint city_id PK,FK
        date date_key PK,FK
        numeric_5_2 temp_max_c
        numeric_5_2 temp_min_c
        numeric_5_2 temp_mean_c
        numeric_6_2 precipitation_mm
        numeric_5_1 wind_max_kmh
        numeric_5_2 sunshine_hours
    }

    fact_air_hourly {
        smallint city_id PK,FK
        timestamptz ts_utc PK
        numeric_7_2 pm10_ugm3
        numeric_7_2 pm25_ugm3
        numeric_7_2 no2_ugm3
        numeric_7_2 o3_ugm3
    }

    fact_air_daily {
        smallint city_id PK,FK
        date date_key PK,FK
        numeric_7_2 pm10_mean
        numeric_7_2 pm25_mean
        numeric_7_2 no2_mean
        numeric_7_2 o3_max8h
        smallint hours_present
    }

    etl_run_log {
        bigint run_id PK
        varchar_100 pipeline_step
        timestamptz started_at
        timestamptz finished_at
        varchar_20 status
        int rows_extracted
        int rows_loaded
        text watermark
        text error_message
    }

    dq_results {
        bigint check_id PK
        bigint run_id FK
        varchar_150 rule_name
        varchar_100 table_name
        varchar_10 severity
        boolean passed
        int failed_rows
        timestamptz checked_at
    }
```

## Derived View
- `mv_o3_daily_max8h(city_id, date_key, o3_max8h)`: unique-indexed materialized view pre-computing the daily maximum of the 8-hour rolling ozone mean from `fact_air_hourly` (used for Query 11 / Query 16 performance proof).
