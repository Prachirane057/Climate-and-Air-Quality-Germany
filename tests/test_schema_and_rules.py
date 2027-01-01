"""Additional tests covering DQ rule definitions, SQL query presence, and city coords."""

from __future__ import annotations

from src.config import GERMAN_STATE_CAPITALS, SQL_DIR
from src.quality.checks import DQ_RULES


def test_all_city_coordinates_within_germany_bbox():
    # Mainland Germany approximate bounding box: lat 47.2..55.1, lon 5.8..15.1
    for city in GERMAN_STATE_CAPITALS:
        assert 47.2 <= city.latitude <= 55.1, f"{city.city_name} lat out of bounds"
        assert 5.8 <= city.longitude <= 15.1, f"{city.city_name} lon out of bounds"


def test_dq_rules_have_unique_names_and_valid_severities():
    names = [r.rule_name for r in DQ_RULES]
    assert len(names) == len(set(names))
    assert all(r.severity in {"ERROR", "WARN"} for r in DQ_RULES)


def test_sql_scripts_exist_and_cover_required_tables():
    schema_sql = (SQL_DIR / "01_schema.sql").read_text(encoding="utf-8")
    for tbl in (
        "dim_city",
        "dim_date",
        "fact_weather_daily",
        "fact_air_hourly",
        "fact_air_daily",
        "etl_run_log",
        "dq_results",
    ):
        assert f"CREATE TABLE IF NOT EXISTS {tbl}" in schema_sql

    queries_sql = (SQL_DIR / "03_analysis_queries.sql").read_text(encoding="utf-8")
    for marker in ("REGR_SLOPE", "CORR(", "ROWS BETWEEN 7 PRECEDING AND CURRENT ROW", "EXPLAIN ANALYZE"):
        assert marker in queries_sql
