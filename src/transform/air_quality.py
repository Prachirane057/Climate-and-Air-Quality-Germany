"""Parse and clean hourly Open-Meteo air quality JSON responses."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import CITY_BY_NAME


def parse_air_quality_payload(payload: dict[str, Any], city_id: int) -> pd.DataFrame:
    """Convert a raw Open-Meteo hourly air quality JSON dict into a normalized DataFrame."""
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    if not times:
        return pd.DataFrame(
            columns=["city_id", "ts_utc", "pm10_ugm3", "pm25_ugm3", "no2_ugm3", "o3_ugm3"]
        )

    df = pd.DataFrame(
        {
            "city_id": city_id,
            "ts_utc": pd.to_datetime(times, utc=True),
            "pm10_ugm3": pd.to_numeric(hourly.get("pm10"), errors="coerce").round(2),
            "pm25_ugm3": pd.to_numeric(hourly.get("pm2_5"), errors="coerce").round(2),
            "no2_ugm3": pd.to_numeric(hourly.get("nitrogen_dioxide"), errors="coerce").round(2),
            "o3_ugm3": pd.to_numeric(hourly.get("ozone"), errors="coerce").round(2),
        }
    )

    # Guard against negative sensor/model noise (clipped to NaN, never silently turned to 0)
    for col in ("pm10_ugm3", "pm25_ugm3", "no2_ugm3", "o3_ugm3"):
        df.loc[df[col] < 0, col] = pd.NA

    return df


def load_air_quality_from_raw(raw_dir: Path) -> pd.DataFrame:
    """Read all raw air_quality_*.json files from disk without calling the API."""
    frames: list[pd.DataFrame] = []

    for path in sorted(raw_dir.glob("air_quality_*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        meta = payload.get("_meta") or {}
        city_id = meta.get("city_id")
        if city_id is None and meta.get("city_name") in CITY_BY_NAME:
            city_id = CITY_BY_NAME[meta["city_name"]].city_id
        if city_id is None:
            continue
        df = parse_air_quality_payload(payload, int(city_id))
        if not df.empty:
            frames.append(df)

    if not frames:
        return pd.DataFrame()

    combined = pd.concat(frames, ignore_index=True)
    combined = combined.drop_duplicates(subset=["city_id", "ts_utc"], keep="last")
    return combined
