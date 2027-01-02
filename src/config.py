"""Central configuration for the Climate and Air Quality Germany pipeline."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "openmeteo"
DOCS_DIR = PROJECT_ROOT / "docs"
SQL_DIR = PROJECT_ROOT / "sql"

load_dotenv(PROJECT_ROOT / ".env")


def normalize_database_url(database_url: str) -> str:
    """Use psycopg2 for Neon and other PostgreSQL URLs in this app."""
    if database_url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + database_url[len("postgresql://") :]
    if database_url.startswith("postgres://"):
        return "postgresql+psycopg2://" + database_url[len("postgres://") :]
    return database_url


DATABASE_URL = normalize_database_url(
    os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://analyst:change_me@localhost:5432/capstone",
    )
)

WEATHER_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

DAILY_WEATHER_VARS = (
    "temperature_2m_max,temperature_2m_min,temperature_2m_mean,"
    "precipitation_sum,wind_speed_10m_max,sunshine_duration"
)
HOURLY_AIR_VARS = "pm10,pm2_5,nitrogen_dioxide,ozone"

WEATHER_START_YEAR = 2015
WEATHER_END_YEAR = 2025
# Default matches the Project 6 ~450k hourly rows target (override via env AQ_START_DATE)
AQ_START_DATE = os.getenv("AQ_START_DATE", "2022-08-01")
AQ_END_DATE = os.getenv("AQ_END_DATE", "2025-12-31")

REQUEST_SLEEP_SECONDS = 1.0
REQUEST_TIMEOUT_SECONDS = 60
MAX_RETRIES = 5
INCREMENTAL_LOOKBACK_DAYS = 10
MIN_HOURS_FOR_DAILY_MEAN = 18

# Thresholds documented from the project specification
HOT_DAY_THRESHOLD_C = 30.0
SUMMER_DAY_THRESHOLD_C = 25.0
FROST_DAY_THRESHOLD_C = 0.0
HEATWAVE_MIN_DAYS = 3
RAIN_DAY_THRESHOLD_MM = 1.0
WHO_PM25_DAILY_GUIDELINE = 15.0
EU_PM10_DAILY_GUIDELINE = 45.0  # WHO 2021 24h reference for context


@dataclass(frozen=True)
class City:
    city_id: int
    city_name: str
    state_name: str
    latitude: float
    longitude: float


# All 16 German federal state capitals
GERMAN_STATE_CAPITALS: list[City] = [
    City(1, "Berlin", "Berlin", 52.52000, 13.40500),
    City(2, "Hamburg", "Hamburg", 53.55108, 9.99368),
    City(3, "Munich", "Bavaria", 48.13512, 11.58198),
    City(4, "Düsseldorf", "North Rhine-Westphalia", 51.22774, 6.77346),
    City(5, "Stuttgart", "Baden-Württemberg", 48.77585, 9.18293),
    City(6, "Dresden", "Saxony", 51.05041, 13.73726),
    City(7, "Hannover", "Lower Saxony", 52.37589, 9.73201),
    City(8, "Mainz", "Rhineland-Palatinate", 49.99286, 8.24725),
    City(9, "Wiesbaden", "Hesse", 50.07822, 8.23976),
    City(10, "Saarbrücken", "Saarland", 49.24016, 6.99693),
    City(11, "Kiel", "Schleswig-Holstein", 54.32329, 10.12277),
    City(12, "Schwerin", "Mecklenburg-Vorpommern", 53.63550, 11.40125),
    City(13, "Potsdam", "Brandenburg", 52.39057, 13.06447),
    City(14, "Magdeburg", "Saxony-Anhalt", 52.12053, 11.62762),
    City(15, "Erfurt", "Thuringia", 50.98477, 11.02988),
    City(16, "Bremen", "Bremen", 53.07930, 8.80169),
]

CITY_BY_NAME: dict[str, City] = {c.city_name: c for c in GERMAN_STATE_CAPITALS}


def slugify_city(city_name: str) -> str:
    """Create a filesystem-safe ASCII slug for raw cache filenames."""
    replacements = {
        "ü": "ue",
        "ä": "ae",
        "ö": "oe",
        "ß": "ss",
        "Ü": "Ue",
        "Ä": "Ae",
        "Ö": "Oe",
    }
    slug = city_name
    for src, dst in replacements.items():
        slug = slug.replace(src, dst)
    return slug.lower().replace(" ", "_")
