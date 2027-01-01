"""Open-Meteo API client with request budgeting, retries, and raw caching."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests

from src.config import (
    AIR_QUALITY_URL,
    AQ_END_DATE,
    AQ_START_DATE,
    DAILY_WEATHER_VARS,
    GERMAN_STATE_CAPITALS,
    HOURLY_AIR_VARS,
    INCREMENTAL_LOOKBACK_DAYS,
    MAX_RETRIES,
    RAW_DIR,
    REQUEST_SLEEP_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    WEATHER_ARCHIVE_URL,
    WEATHER_END_YEAR,
    WEATHER_START_YEAR,
    City,
    slugify_city,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RequestPlanItem:
    city: City
    source: str  # "weather" or "air_quality"
    period_label: str
    start_date: str
    end_date: str


def _year_periods(start: date, end: date) -> list[tuple[str, str, str]]:
    """Split a date range into calendar-year chunks."""
    periods: list[tuple[str, str, str]] = []
    for yr in range(start.year, end.year + 1):
        p_start = max(start, date(yr, 1, 1))
        p_end = min(end, date(yr, 12, 31))
        periods.append((str(yr), p_start.isoformat(), p_end.isoformat()))
    return periods


def plan_requests(
    mode: str = "full",
    cities: list[City] | None = None,
    weather_start_year: int = WEATHER_START_YEAR,
    weather_end_year: int = WEATHER_END_YEAR,
    aq_start_date: str = AQ_START_DATE,
    aq_end_date: str = AQ_END_DATE,
    reference_date: date | None = None,
    include_air_quality: bool = True,
) -> list[RequestPlanItem]:
    """Return the exact list of (city, source, period) API requests before sending any."""
    selected = cities if cities is not None else GERMAN_STATE_CAPITALS
    plan: list[RequestPlanItem] = []

    if mode == "incremental":
        end = reference_date or date.fromisoformat(aq_end_date)
        start = end - timedelta(days=INCREMENTAL_LOOKBACK_DAYS - 1)
        label = f"inc_{start.isoformat()}_{end.isoformat()}"
        for city in selected:
            plan.append(
                RequestPlanItem(city, "weather", label, start.isoformat(), end.isoformat())
            )
            if include_air_quality:
                plan.append(
                    RequestPlanItem(city, "air_quality", label, start.isoformat(), end.isoformat())
                )
        return plan

    w_start = date(weather_start_year, 1, 1)
    w_end = date(weather_end_year, 12, 31)
    w_periods = _year_periods(w_start, w_end)

    for city in selected:
        for label, s_dt, e_dt in w_periods:
            plan.append(RequestPlanItem(city, "weather", label, s_dt, e_dt))

    if include_air_quality:
        aq_periods = _year_periods(date.fromisoformat(aq_start_date), date.fromisoformat(aq_end_date))
        for city in selected:
            for label, s_dt, e_dt in aq_periods:
                plan.append(RequestPlanItem(city, "air_quality", label, s_dt, e_dt))

    return plan


def print_request_plan(plan: list[RequestPlanItem]) -> None:
    """Log a readable summary of the API request budget prior to extraction."""
    weather_count = sum(1 for item in plan if item.source == "weather")
    aq_count = sum(1 for item in plan if item.source == "air_quality")
    cities_count = len({item.city.city_name for item in plan})
    logger.info(
        "Request budget plan: %d total calls (%d weather, %d air_quality) across %d cities",
        len(plan),
        weather_count,
        aq_count,
        cities_count,
    )
    print(
        f"Request plan: {len(plan)} total requests "
        f"({weather_count} weather, {aq_count} air_quality) "
        f"for {cities_count} cities."
    )


def get_json(
    url: str,
    params: dict[str, Any],
    retries: int = MAX_RETRIES,
    sleep_seconds: float = REQUEST_SLEEP_SECONDS,
) -> dict[str, Any] | None:
    """GET JSON with exponential backoff on HTTP 429 and transient request errors."""
    for attempt in range(retries):
        try:
            response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
            if response.status_code == 429:
                wait = 10 * (2**attempt)
                logger.warning("HTTP 429 rate-limited; backing off %ss (attempt %d/%d)", wait, attempt + 1, retries)
                time.sleep(wait)
                continue
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as exc:
            wait = 2**attempt
            logger.warning("Request failed (attempt %d/%d): %s; sleeping %ss", attempt + 1, retries, exc, wait)
            time.sleep(wait)
        finally:
            if sleep_seconds > 0:
                time.sleep(sleep_seconds)
    logger.error("Exhausted %d retries for %s with params=%s", retries, url, params)
    return None


def raw_file_path(item: RequestPlanItem, raw_dir: Path = RAW_DIR) -> Path:
    """Deterministic raw JSON path: one file per city, source, and period."""
    slug = slugify_city(item.city.city_name)
    return raw_dir / f"{item.source}_{slug}_{item.period_label}.json"


def fetch_item(
    item: RequestPlanItem,
    raw_dir: Path = RAW_DIR,
    force: bool = False,
    retries: int = MAX_RETRIES,
) -> Path | None:
    """Fetch a single planned request and persist the raw response JSON."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    target = raw_file_path(item, raw_dir)

    if target.exists() and not force:
        logger.debug("Using cached raw file %s", target.name)
        return target

    if item.source == "weather":
        url = WEATHER_ARCHIVE_URL
        params = {
            "latitude": item.city.latitude,
            "longitude": item.city.longitude,
            "start_date": item.start_date,
            "end_date": item.end_date,
            "daily": DAILY_WEATHER_VARS,
            "timezone": "UTC",
        }
    elif item.source == "air_quality":
        url = AIR_QUALITY_URL
        params = {
            "latitude": item.city.latitude,
            "longitude": item.city.longitude,
            "start_date": item.start_date,
            "end_date": item.end_date,
            "hourly": HOURLY_AIR_VARS,
            "timezone": "UTC",
        }
    else:
        raise ValueError(f"Unsupported source: {item.source}")

    payload = get_json(url, params, retries=retries)
    if payload is None:
        return None

    payload["_meta"] = {
        "city_id": item.city.city_id,
        "city_name": item.city.city_name,
        "source": item.source,
        "period_label": item.period_label,
        "start_date": item.start_date,
        "end_date": item.end_date,
    }
    target.write_text(json.dumps(payload), encoding="utf-8")
    return target
