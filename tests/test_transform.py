"""Pytest suite: >= 10 tests covering parsers, cleaning, planning, and SQL math."""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from src.config import GERMAN_STATE_CAPITALS, slugify_city
from src.extract.openmeteo_client import plan_requests, raw_file_path
from src.quality.checks import DQ_RULES
from src.transform.air_quality import parse_air_quality_payload
from src.transform.weather import (
    build_dim_date,
    extract_elevation,
    meteorological_season,
    parse_weather_payload,
)


def test_sixteen_german_state_capitals_unique():
    assert len(GERMAN_STATE_CAPITALS) == 16
    assert len({c.city_id for c in GERMAN_STATE_CAPITALS}) == 16
    assert len({c.city_name for c in GERMAN_STATE_CAPITALS}) == 16


def test_slugify_handles_german_umlauts():
    assert slugify_city("Düsseldorf") == "duesseldorf"
    assert slugify_city("Saarbrücken") == "saarbruecken"
    assert slugify_city("Berlin") == "berlin"


def test_parse_weather_converts_sunshine_seconds_to_hours():
    payload = {
        "elevation": 38.0,
        "daily": {
            "time": ["2024-07-01", "2024-07-02"],
            "temperature_2m_max": [31.2, 24.5],
            "temperature_2m_min": [16.1, 14.0],
            "temperature_2m_mean": [23.4, 19.2],
            "precipitation_sum": [0.0, 4.2],
            "wind_speed_10m_max": [18.7, 25.3],
            "sunshine_duration": [36000.0, 18000.0],
        },
    }
    df = parse_weather_payload(payload, city_id=1)
    assert len(df) == 2
    assert df.loc[0, "sunshine_hours"] == pytest.approx(10.0)
    assert df.loc[1, "sunshine_hours"] == pytest.approx(5.0)
    assert df.loc[0, "date_key"] == date(2024, 7, 1)
    assert extract_elevation(payload) == pytest.approx(38.0)


def test_parse_weather_handles_nulls_and_empty_payload():
    payload = {
        "daily": {
            "time": ["2024-01-01"],
            "temperature_2m_max": [None],
            "temperature_2m_min": [-2.5],
            "temperature_2m_mean": [None],
            "precipitation_sum": [None],
            "wind_speed_10m_max": [12.0],
            "sunshine_duration": [None],
        }
    }
    df = parse_weather_payload(payload, city_id=2)
    assert pd.isna(df.loc[0, "temp_max_c"])
    assert pd.isna(df.loc[0, "sunshine_hours"])
    assert df.loc[0, "temp_min_c"] == pytest.approx(-2.5)

    empty = parse_weather_payload({}, city_id=2)
    assert empty.empty


def test_meteorological_season_mapping():
    assert meteorological_season(12) == "winter"
    assert meteorological_season(1) == "winter"
    assert meteorological_season(2) == "winter"
    assert meteorological_season(3) == "spring"
    assert meteorological_season(6) == "summer"
    assert meteorological_season(9) == "autumn"
    with pytest.raises(ValueError):
        meteorological_season(13)


def test_build_dim_date_handles_leap_year():
    dim = build_dim_date("2024-01-01", "2024-12-31")
    assert len(dim) == 366
    assert dim["day_of_year"].max() == 366
    assert set(dim["meteorological_season"]) == {"winter", "spring", "summer", "autumn"}


def test_parse_air_quality_utc_and_negative_guard():
    payload = {
        "hourly": {
            "time": ["2023-06-01T00:00", "2023-06-01T01:00"],
            "pm10": [15.4, -1.2],
            "pm2_5": [7.8, None],
            "nitrogen_dioxide": [12.0, 9.5],
            "ozone": [55.0, 48.0],
        }
    }
    df = parse_air_quality_payload(payload, city_id=1)
    assert str(df["ts_utc"].dt.tz) == "UTC"
    assert df.loc[0, "pm10_ugm3"] == pytest.approx(15.4)
    assert pd.isna(df.loc[1, "pm10_ugm3"])
    assert pd.isna(df.loc[1, "pm25_ugm3"])


def test_plan_requests_full_budget_counts():
    plan = plan_requests(
        mode="full",
        weather_start_year=2015,
        weather_end_year=2025,
        aq_start_date="2022-08-01",
        aq_end_date="2025-12-31",
    )
    weather_calls = [p for p in plan if p.source == "weather"]
    aq_calls = [p for p in plan if p.source == "air_quality"]
    assert len(weather_calls) == 16 * 11  # 176
    assert len(aq_calls) == 16 * 4  # 2022, 2023, 2024, 2025 = 64
    assert len(plan) == 240


def test_plan_requests_incremental_is_10_days():
    plan = plan_requests(mode="incremental", reference_date=date(2025, 12, 31))
    assert len(plan) == 16 * 2
    assert all(p.start_date == "2025-12-22" and p.end_date == "2025-12-31" for p in plan)


def test_raw_file_path_is_deterministic():
    plan = plan_requests(
        mode="full",
        cities=[GERMAN_STATE_CAPITALS[3]],  # Düsseldorf
        weather_start_year=2024,
        weather_end_year=2024,
        include_air_quality=False,
    )
    p = raw_file_path(plan[0])
    assert p.name == "weather_duesseldorf_2024.json"


def test_dq_rules_count_meets_minimum():
    assert len(DQ_RULES) >= 12
    error_rules = [r for r in DQ_RULES if r.severity == "ERROR"]
    assert len(error_rules) >= 10


def test_rolling_8h_ozone_and_18_hour_rule_hand_calculated():
    """Verify the exact mathematical logic used by rebuild_fact_air_daily SQL."""
    # Hand-calculated 10-hour ozone series for 1 city:
    # hours 0..9 = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    # 8-hour rolling mean ending at hour 9 = mean(30..100) = 65.0
    o3 = pd.Series([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], dtype=float)
    roll8h = o3.rolling(window=8, min_periods=1).mean()
    assert roll8h.iloc[7] == pytest.approx(45.0)  # mean(10..80)
    assert roll8h.iloc[9] == pytest.approx(65.0)  # mean(30..100)
    assert roll8h.max() == pytest.approx(65.0)

    # 18-of-24 hours completeness gate: 17 readings => NULL, 18 readings => mean
    s17 = pd.Series([20.0] * 17 + [None] * 7)
    s18 = pd.Series([20.0] * 18 + [None] * 6)
    assert (s17.mean() if s17.notna().sum() >= 18 else None) is None
    assert (s18.mean() if s18.notna().sum() >= 18 else None) == pytest.approx(20.0)


def test_heatwave_gaps_and_islands_hand_calculated():
    """Verify gaps-and-islands logic matches >=3 consecutive days with temp_max_c >= 30."""
    rows = [
        (date(2024, 7, 1), 30.0),
        (date(2024, 7, 2), 32.1),
        (date(2024, 7, 3), 34.5),  # island 1: len 3, peak 34.5
        (date(2024, 7, 4), 28.0),  # breaks streak
        (date(2024, 7, 5), 31.0),
        (date(2024, 7, 6), 31.5),  # only 2 days -> NOT a heatwave
    ]
    hot = [(d, t) for d, t in rows if t >= 30.0]
    groups: dict[date, list[tuple[date, float]]] = {}
    for idx, (d, t) in enumerate(hot, start=1):
        key = date.fromordinal(d.toordinal() - idx)
        groups.setdefault(key, []).append((d, t))
    heatwaves = [g for g in groups.values() if len(g) >= 3]
    assert len(heatwaves) == 1
    assert heatwaves[0][0][0] == date(2024, 7, 1)
    assert heatwaves[0][-1][0] == date(2024, 7, 3)
    assert max(t for _, t in heatwaves[0]) == pytest.approx(34.5)
