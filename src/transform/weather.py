"""Parse and clean daily Open-Meteo weather JSON responses."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import CITY_BY_NAME


def parse_weather_payload(payload: dict[str, Any], city_id: int) -> pd.DataFrame:
    """Convert a raw Open-Meteo daily weather JSON dict into a normalized DataFrame."""
    daily = payload.get("daily") or {}
    times = daily.get("time") or []
    if not times:
        return pd.DataFrame(
            columns=[
                "city_id",
                "date_key",
                "temp_max_c",
                "temp_min_c",
                "temp_mean_c",
                "precipitation_mm",
                "wind_max_kmh",
                "sunshine_hours",
            ]
        )

    df = pd.DataFrame(
        {
            "city_id": city_id,
            "date_key": pd.to_datetime(times, format="%Y-%m-%d").date,
            "temp_max_c": pd.to_numeric(daily.get("temperature_2m_max"), errors="coerce"),
            "temp_min_c": pd.to_numeric(daily.get("temperature_2m_min"), errors="coerce"),
            "temp_mean_c": pd.to_numeric(daily.get("temperature_2m_mean"), errors="coerce"),
            "precipitation_mm": pd.to_numeric(daily.get("precipitation_sum"), errors="coerce"),
            "wind_max_kmh": pd.to_numeric(daily.get("wind_speed_10m_max"), errors="coerce"),
            # API returns sunshine_duration in seconds; convert to hours
            "sunshine_hours": pd.to_numeric(daily.get("sunshine_duration"), errors="coerce") / 3600.0,
        }
    )

    # Round to match PostgreSQL NUMERIC precision
    df["temp_max_c"] = df["temp_max_c"].round(2)
    df["temp_min_c"] = df["temp_min_c"].round(2)
    df["temp_mean_c"] = df["temp_mean_c"].round(2)
    df["precipitation_mm"] = df["precipitation_mm"].round(2)
    df["wind_max_kmh"] = df["wind_max_kmh"].round(1)
    df["sunshine_hours"] = df["sunshine_hours"].round(2)

    return df


def extract_elevation(payload: dict[str, Any]) -> float | None:
    """Safely extract elevation in meters from an Open-Meteo response."""
    elev = payload.get("elevation")
    if elev is None:
        return None
    try:
        return round(float(elev), 1)
    except (TypeError, ValueError):
        return None


def meteorological_season(month: int) -> str:
    """Map calendar month (1-12) to meteorological season."""
    if month in (12, 1, 2):
        return "winter"
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    if month in (9, 10, 11):
        return "autumn"
    raise ValueError(f"Invalid month: {month}")


def build_dim_date(start_date: str, end_date: str) -> pd.DataFrame:
    """Generate the dim_date dimension table over [start_date, end_date]."""
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    return pd.DataFrame(
        {
            "date_key": dates.date,
            "year": dates.year.astype(int),
            "month": dates.month.astype(int),
            "day_of_year": dates.dayofyear.astype(int),
            "meteorological_season": [meteorological_season(m) for m in dates.month],
        }
    )


def load_weather_from_raw(raw_dir: Path) -> tuple[pd.DataFrame, dict[int, float | None]]:
    """Read all raw weather_*.json files from disk without calling the API."""
    frames: list[pd.DataFrame] = []
    elevations: dict[int, float | None] = {}

    for path in sorted(raw_dir.glob("weather_*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        meta = payload.get("_meta") or {}
        city_id = meta.get("city_id")
        if city_id is None and meta.get("city_name") in CITY_BY_NAME:
            city_id = CITY_BY_NAME[meta["city_name"]].city_id
        if city_id is None:
            continue
        city_id = int(city_id)
        if city_id not in elevations:
            elevations[city_id] = extract_elevation(payload)
        df = parse_weather_payload(payload, city_id)
        if not df.empty:
            frames.append(df)

    if not frames:
        return pd.DataFrame(), elevations

    combined = pd.concat(frames, ignore_index=True)
    # Deduplicate keeping latest row when incremental files overlap full-year files
    combined = combined.drop_duplicates(subset=["city_id", "date_key"], keep="last")
    return combined, elevations
