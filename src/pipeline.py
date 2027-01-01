"""End-to-end Prefect-orchestrated ETL pipeline for Project 6.

Usage:
    python -m src.pipeline --mode full
    python -m src.pipeline --mode incremental
    python -m src.pipeline --mode full --skip-extract
"""

from __future__ import annotations

import argparse
import logging
from datetime import date

import pandas as pd
from prefect import flow, task
from prefect.task_runners import ThreadPoolTaskRunner

from src.config import (
    AQ_END_DATE,
    GERMAN_STATE_CAPITALS,
    RAW_DIR,
    WEATHER_END_YEAR,
    WEATHER_START_YEAR,
)
from src.extract.openmeteo_client import (
    RequestPlanItem,
    fetch_item,
    plan_requests,
    print_request_plan,
)
from src.load.db import (
    apply_indexes,
    copy_upsert_air_hourly,
    get_engine,
    init_schema,
    logged_step,
    rebuild_fact_air_daily,
    upsert,
)
from src.quality.checks import run_data_quality_checks
from src.transform.air_quality import load_air_quality_from_raw
from src.transform.weather import build_dim_date, load_weather_from_raw

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@task(retries=3, retry_delay_seconds=5, name="fetch-openmeteo-chunk")
def fetch_chunk_task(item: RequestPlanItem, force: bool = False) -> str | None:
    """Prefect task: fetch one (city, source, period) payload and save to data/raw/."""
    path = fetch_item(item, raw_dir=RAW_DIR, force=force)
    return str(path) if path else None


def _build_dim_city_df(elevations: dict[int, float | None]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "city_id": city.city_id,
                "city_name": city.city_name,
                "state_name": city.state_name,
                "latitude": city.latitude,
                "longitude": city.longitude,
                "elevation_m": elevations.get(city.city_id),
            }
            for city in GERMAN_STATE_CAPITALS
        ]
    )


@flow(
    name="climate-air-quality-germany-etl",
    task_runner=ThreadPoolTaskRunner(max_workers=2),
    log_prints=True,
)
def run_pipeline(
    mode: str = "full",
    skip_extract: bool = False,
    include_air_quality: bool = True,
) -> None:
    """Run extract -> transform -> load -> DQ checks -> mart refresh in order."""
    engine = get_engine()
    init_schema(engine)

    # 1. Extract (with request budget plan & max 2 parallel tasks)
    if not skip_extract:
        plan = plan_requests(
            mode=mode,
            reference_date=date.fromisoformat(AQ_END_DATE),
            include_air_quality=include_air_quality,
        )
        print_request_plan(plan)

        force = mode == "incremental"
        with logged_step(engine, f"extract_{mode}", watermark=AQ_END_DATE) as step:
            futures = [fetch_chunk_task.submit(item, force=force) for item in plan]
            paths = [f.result() for f in futures]
            fetched_ok = sum(1 for p in paths if p is not None)
            step["rows_extracted"] = len(plan)
            step["rows_loaded"] = fetched_ok
            print(f"Extraction complete: {fetched_ok}/{len(plan)} raw files ready.")
    else:
        print("Skipping API extraction — rebuilding database purely from data/raw/.")

    # 2. Transform & Load dimensions + fact_weather_daily
    with logged_step(engine, "load_weather_and_dims", watermark=str(WEATHER_END_YEAR)) as step:
        weather_df, elevations = load_weather_from_raw(RAW_DIR)
        dim_city_df = _build_dim_city_df(elevations)
        dim_date_df = build_dim_date(f"{WEATHER_START_YEAR}-01-01", f"{WEATHER_END_YEAR}-12-31")

        n_cities = upsert(engine, dim_city_df, "dim_city", ["city_id"])
        n_dates = upsert(engine, dim_date_df, "dim_date", ["date_key"])
        n_weather = upsert(engine, weather_df, "fact_weather_daily", ["city_id", "date_key"])

        step["rows_extracted"] = len(weather_df)
        step["rows_loaded"] = n_cities + n_dates + n_weather
        print(f"Loaded dim_city={n_cities}, dim_date={n_dates}, fact_weather_daily={n_weather}.")

    # 3. Transform & Bulk COPY Load fact_air_hourly
    if include_air_quality:
        with logged_step(engine, "load_air_hourly", watermark=AQ_END_DATE) as step:
            aq_df = load_air_quality_from_raw(RAW_DIR)
            n_aq = copy_upsert_air_hourly(engine, aq_df)
            step["rows_extracted"] = len(aq_df)
            step["rows_loaded"] = n_aq
            print(f"Bulk COPY upserted fact_air_hourly={n_aq} rows.")

    # 4. Data-quality checks (ERROR failure halts mart refresh)
    with logged_step(engine, "data_quality_checks") as step:
        passed, dq_rows = run_data_quality_checks(engine, run_id=int(step["run_id"]))
        step["rows_extracted"] = len(dq_rows)
        step["rows_loaded"] = sum(1 for r in dq_rows if r["passed"])
        if not passed:
            failed_errors = [
                f"{r['rule_name']} ({r['failed_rows']} rows)"
                for r in dq_rows
                if not r["passed"] and r["severity"] == "ERROR"
            ]
            raise RuntimeError(
                f"Data-quality gate failed; aborting mart load: {', '.join(failed_errors)}"
            )
        print(f"All ERROR data-quality rules passed ({step['rows_loaded']}/{len(dq_rows)} total rules passed).")

    # 5. Rebuild derived fact_air_daily strictly in SQL + apply indexes & materialized view
    with logged_step(engine, "refresh_marts_and_indexes") as step:
        n_daily_aq = rebuild_fact_air_daily(engine) if include_air_quality else 0
        apply_indexes(engine)
        step["rows_extracted"] = n_daily_aq
        step["rows_loaded"] = n_daily_aq
        print(f"Refreshed fact_air_daily ({n_daily_aq} rows) and indexes/materialized view.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Climate & Air Quality Germany ETL pipeline")
    parser.add_argument(
        "--mode",
        choices=["full", "incremental"],
        default="full",
        help="full reloads all configured periods; incremental fetches the last 10 days.",
    )
    parser.add_argument(
        "--skip-extract",
        action="store_true",
        help="Skip API calls and rebuild PostgreSQL purely from data/raw/.",
    )
    parser.add_argument(
        "--skip-aq",
        action="store_true",
        help="Run weather pipeline only (useful for quick checks).",
    )
    args = parser.parse_args()
    run_pipeline(
        mode=args.mode,
        skip_extract=args.skip_extract,
        include_air_quality=not args.skip_aq,
    )


if __name__ == "__main__":
    main()
