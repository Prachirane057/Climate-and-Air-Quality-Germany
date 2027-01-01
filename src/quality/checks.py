"""14 SQL data-quality rules executed after loading staging/fact tables.

Every rule persists a row in `dq_results`. Any failed `ERROR` rule stops
the mart rebuild step as required by Project 6.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import Engine, text

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DQRule:
    rule_name: str
    table_name: str
    severity: str  # "ERROR" or "WARN"
    sql: str  # Must return a single integer: count of failing rows (0 = pass)


DQ_RULES: list[DQRule] = [
    DQRule(
        rule_name="dim_city_has_exactly_16_capitals",
        table_name="dim_city",
        severity="ERROR",
        sql="SELECT ABS(COUNT(*) - 16) FROM dim_city",
    ),
    DQRule(
        rule_name="no_duplicate_weather_keys",
        table_name="fact_weather_daily",
        severity="ERROR",
        sql="""
            SELECT COALESCE(SUM(cnt - 1), 0)
            FROM (
                SELECT city_id, date_key, COUNT(*) AS cnt
                FROM fact_weather_daily
                GROUP BY city_id, date_key
                HAVING COUNT(*) > 1
            ) d
        """,
    ),
    DQRule(
        rule_name="temp_min_le_mean_le_max",
        table_name="fact_weather_daily",
        severity="ERROR",
        sql="""
            SELECT COUNT(*)
            FROM fact_weather_daily
            WHERE (temp_min_c IS NOT NULL AND temp_max_c IS NOT NULL AND temp_min_c > temp_max_c)
               OR (temp_min_c IS NOT NULL AND temp_mean_c IS NOT NULL AND temp_mean_c < temp_min_c - 0.5)
               OR (temp_max_c IS NOT NULL AND temp_mean_c IS NOT NULL AND temp_mean_c > temp_max_c + 0.5)
        """,
    ),
    DQRule(
        rule_name="temperature_within_germany_physical_bounds",
        table_name="fact_weather_daily",
        severity="ERROR",
        sql="""
            SELECT COUNT(*)
            FROM fact_weather_daily
            WHERE temp_min_c < -35 OR temp_max_c > 45 OR temp_mean_c < -35 OR temp_mean_c > 45
        """,
    ),
    DQRule(
        rule_name="precipitation_non_negative",
        table_name="fact_weather_daily",
        severity="ERROR",
        sql="SELECT COUNT(*) FROM fact_weather_daily WHERE precipitation_mm < 0",
    ),
    DQRule(
        rule_name="wind_speed_between_0_and_200_kmh",
        table_name="fact_weather_daily",
        severity="ERROR",
        sql="SELECT COUNT(*) FROM fact_weather_daily WHERE wind_max_kmh < 0 OR wind_max_kmh > 200",
    ),
    DQRule(
        rule_name="sunshine_hours_between_0_and_18",
        table_name="fact_weather_daily",
        severity="WARN",
        sql="SELECT COUNT(*) FROM fact_weather_daily WHERE sunshine_hours < 0 OR sunshine_hours > 18",
    ),
    DQRule(
        rule_name="no_future_weather_dates",
        table_name="fact_weather_daily",
        severity="ERROR",
        sql="SELECT COUNT(*) FROM fact_weather_daily WHERE date_key > CURRENT_DATE",
    ),
    DQRule(
        rule_name="all_weather_dates_in_dim_date",
        table_name="fact_weather_daily",
        severity="ERROR",
        sql="""
            SELECT COUNT(*)
            FROM fact_weather_daily w
            LEFT JOIN dim_date d ON d.date_key = w.date_key
            WHERE d.date_key IS NULL
        """,
    ),
    DQRule(
        rule_name="all_16_cities_present_every_weather_date",
        table_name="fact_weather_daily",
        severity="ERROR",
        sql="""
            SELECT COUNT(*)
            FROM (
                SELECT date_key
                FROM fact_weather_daily
                GROUP BY date_key
                HAVING COUNT(DISTINCT city_id) <> 16
            ) g
        """,
    ),
    DQRule(
        rule_name="no_duplicate_air_hourly_keys",
        table_name="fact_air_hourly",
        severity="ERROR",
        sql="""
            SELECT COALESCE(SUM(cnt - 1), 0)
            FROM (
                SELECT city_id, ts_utc, COUNT(*) AS cnt
                FROM fact_air_hourly
                GROUP BY city_id, ts_utc
                HAVING COUNT(*) > 1
            ) d
        """,
    ),
    DQRule(
        rule_name="pollutant_values_non_negative",
        table_name="fact_air_hourly",
        severity="ERROR",
        sql="""
            SELECT COUNT(*)
            FROM fact_air_hourly
            WHERE pm10_ugm3 < 0 OR pm25_ugm3 < 0 OR no2_ugm3 < 0 OR o3_ugm3 < 0
        """,
    ),
    DQRule(
        rule_name="no_future_air_hourly_timestamps",
        table_name="fact_air_hourly",
        severity="ERROR",
        sql="SELECT COUNT(*) FROM fact_air_hourly WHERE ts_utc > now() + interval '1 day'",
    ),
    DQRule(
        rule_name="air_quality_monthly_completeness_ge_90_pct",
        table_name="fact_air_hourly",
        severity="WARN",
        sql="""
            WITH bounds AS (
                SELECT
                    MIN((ts_utc AT TIME ZONE 'UTC')::date) AS min_dt,
                    MAX((ts_utc AT TIME ZONE 'UTC')::date) AS max_dt
                FROM fact_air_hourly
            ),
            expected AS (
                SELECT
                    c.city_id,
                    d.year,
                    d.month,
                    COUNT(*) * 24 AS expected_hours
                FROM dim_city c
                CROSS JOIN dim_date d
                CROSS JOIN bounds b
                WHERE b.min_dt IS NOT NULL
                  AND d.date_key BETWEEN b.min_dt AND b.max_dt
                GROUP BY c.city_id, d.year, d.month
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
            SELECT COUNT(*)
            FROM expected e
            LEFT JOIN actual a
              ON a.city_id = e.city_id AND a.year = e.year AND a.month = e.month
            WHERE COALESCE(a.actual_hours, 0)::numeric / NULLIF(e.expected_hours, 0) < 0.90
        """,
    ),
]


def run_data_quality_checks(engine: Engine, run_id: int | None = None) -> tuple[bool, list[dict]]:
    """Run all DQ rules, store outcomes in dq_results, and return (all_errors_passed, results)."""
    results: list[dict] = []
    any_error_failed = False

    with engine.begin() as conn:
        for rule in DQ_RULES:
            failed_rows = int(conn.execute(text(rule.sql)).scalar() or 0)
            passed = failed_rows == 0
            if not passed and rule.severity == "ERROR":
                any_error_failed = True
            conn.execute(
                text(
                    """
                    INSERT INTO dq_results (run_id, rule_name, table_name, severity, passed, failed_rows)
                    VALUES (:run_id, :rule_name, :table_name, :severity, :passed, :failed_rows)
                    """
                ),
                {
                    "run_id": run_id,
                    "rule_name": rule.rule_name,
                    "table_name": rule.table_name,
                    "severity": rule.severity,
                    "passed": passed,
                    "failed_rows": failed_rows,
                },
            )
            results.append(
                {
                    "rule_name": rule.rule_name,
                    "table_name": rule.table_name,
                    "severity": rule.severity,
                    "passed": passed,
                    "failed_rows": failed_rows,
                }
            )
            status_lbl = "PASS" if passed else f"FAIL ({rule.severity}, {failed_rows} rows)"
            logger.info("DQ [%s] %s: %s", rule.table_name, rule.rule_name, status_lbl)

    return (not any_error_failed), results
