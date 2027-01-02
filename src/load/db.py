"""PostgreSQL database layer: schema setup, COPY staging, idempotent upserts, and mart refresh."""

from __future__ import annotations

import io
import logging
from contextlib import contextmanager
from typing import Iterator

import pandas as pd
from sqlalchemy import Engine, create_engine, text

from src.config import DATABASE_URL, SQL_DIR, normalize_database_url

logger = logging.getLogger(__name__)


def get_engine(database_url: str = DATABASE_URL) -> Engine:
    """Create a SQLAlchemy engine pointing at PostgreSQL."""
    return create_engine(
        normalize_database_url(database_url),
        future=True,
        pool_pre_ping=True,
    )


def execute_sql_file(engine: Engine, filename: str) -> None:
    """Execute a SQL script from the sql/ directory."""
    path = SQL_DIR / filename
    sql_text = path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(sql_text))
    logger.info("Executed SQL file: %s", filename)


def init_schema(engine: Engine) -> None:
    """Create all star-schema and shared audit tables."""
    execute_sql_file(engine, "01_schema.sql")


def apply_indexes(engine: Engine) -> None:
    """Create performance indexes and the mv_o3_daily_max8h materialized view."""
    execute_sql_file(engine, "02_indexes.sql")


def start_run_log(engine: Engine, pipeline_step: str, watermark: str | None = None) -> int:
    """Insert a RUNNING row into etl_run_log and return its run_id."""
    with engine.begin() as conn:
        run_id = conn.execute(
            text(
                """
                INSERT INTO etl_run_log (pipeline_step, status, watermark)
                VALUES (:step, 'RUNNING', :watermark)
                RETURNING run_id
                """
            ),
            {"step": pipeline_step, "watermark": watermark},
        ).scalar_one()
    return int(run_id)


def finish_run_log(
    engine: Engine,
    run_id: int,
    status: str,
    rows_extracted: int | None = None,
    rows_loaded: int | None = None,
    error_message: str | None = None,
) -> None:
    """Mark an etl_run_log entry as SUCCESS or FAILED."""
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                UPDATE etl_run_log
                SET finished_at = now(),
                    status = :status,
                    rows_extracted = :rows_extracted,
                    rows_loaded = :rows_loaded,
                    error_message = :error_message
                WHERE run_id = :run_id
                """
            ),
            {
                "run_id": run_id,
                "status": status,
                "rows_extracted": rows_extracted,
                "rows_loaded": rows_loaded,
                "error_message": error_message,
            },
        )


@contextmanager
def logged_step(
    engine: Engine, pipeline_step: str, watermark: str | None = None
) -> Iterator[dict[str, int | str | None]]:
    """Context manager that logs start, completion, row counts, and errors to etl_run_log."""
    run_id = start_run_log(engine, pipeline_step, watermark=watermark)
    stats: dict[str, int | str | None] = {
        "run_id": run_id,
        "rows_extracted": 0,
        "rows_loaded": 0,
    }
    try:
        yield stats
        finish_run_log(
            engine,
            run_id,
            status="SUCCESS",
            rows_extracted=int(stats.get("rows_extracted") or 0),
            rows_loaded=int(stats.get("rows_loaded") or 0),
        )
    except Exception as exc:
        finish_run_log(
            engine,
            run_id,
            status="FAILED",
            rows_extracted=int(stats.get("rows_extracted") or 0),
            rows_loaded=int(stats.get("rows_loaded") or 0),
            error_message=str(exc)[:2000],
        )
        raise


def upsert(engine: Engine, df: pd.DataFrame, table: str, key_cols: list[str]) -> int:
    """Load a DataFrame into `table` idempotently using INSERT ... ON CONFLICT."""
    if df.empty:
        return 0

    stage = f"stg_{table}"
    df.to_sql(stage, engine, if_exists="replace", index=False, method="multi", chunksize=5000)

    cols = list(df.columns)
    update_cols = [c for c in cols if c not in key_cols]
    if update_cols:
        action = "DO UPDATE SET " + ", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)
    else:
        action = "DO NOTHING"

    sql = f"""
        INSERT INTO {table} ({", ".join(cols)})
        SELECT {", ".join(cols)} FROM {stage}
        ON CONFLICT ({", ".join(key_cols)}) {action};
    """
    with engine.begin() as conn:
        conn.execute(text(sql))
        conn.execute(text(f"DROP TABLE IF EXISTS {stage}"))
    return len(df)


def copy_upsert_air_hourly(engine: Engine, df: pd.DataFrame) -> int:
    """Bulk-load hourly air quality rows via PostgreSQL COPY into staging, then upsert."""
    if df.empty:
        return 0

    cols = ["city_id", "ts_utc", "pm10_ugm3", "pm25_ugm3", "no2_ugm3", "o3_ugm3"]
    ordered = df[cols].copy()
    ordered["ts_utc"] = pd.to_datetime(ordered["ts_utc"], utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    buf = io.StringIO()
    ordered.to_csv(buf, index=False, header=False, na_rep="")
    buf.seek(0)

    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS stg_fact_air_hourly")
            cur.execute(
                """
                CREATE TEMP TABLE stg_fact_air_hourly (
                    city_id    SMALLINT,
                    ts_utc     TIMESTAMPTZ,
                    pm10_ugm3  NUMERIC(7,2),
                    pm25_ugm3  NUMERIC(7,2),
                    no2_ugm3   NUMERIC(7,2),
                    o3_ugm3    NUMERIC(7,2)
                ) ON COMMIT DROP
                """
            )
            cur.copy_expert(
                "COPY stg_fact_air_hourly (city_id, ts_utc, pm10_ugm3, pm25_ugm3, no2_ugm3, o3_ugm3) "
                "FROM STDIN WITH (FORMAT CSV, NULL '')",
                buf,
            )
            cur.execute(
                """
                INSERT INTO fact_air_hourly (city_id, ts_utc, pm10_ugm3, pm25_ugm3, no2_ugm3, o3_ugm3)
                SELECT city_id, ts_utc, pm10_ugm3, pm25_ugm3, no2_ugm3, o3_ugm3
                FROM stg_fact_air_hourly
                ON CONFLICT (city_id, ts_utc) DO UPDATE SET
                    pm10_ugm3 = EXCLUDED.pm10_ugm3,
                    pm25_ugm3 = EXCLUDED.pm25_ugm3,
                    no2_ugm3  = EXCLUDED.no2_ugm3,
                    o3_ugm3   = EXCLUDED.o3_ugm3
                """
            )
        raw_conn.commit()
    except Exception:
        raw_conn.rollback()
        raise
    finally:
        raw_conn.close()

    return len(df)


def rebuild_fact_air_daily(engine: Engine) -> int:
    """Rebuild fact_air_daily strictly in SQL from fact_air_hourly inside one transaction.

    Rules from specification:
    - Daily means (pm10_mean, pm25_mean, no2_mean) populated ONLY when >= 18 of 24 hours exist.
    - o3_max8h is the daily maximum of the 8-hour rolling ozone mean per city.
    """
    sql = """
        WITH hourly_rolling AS (
            SELECT
                city_id,
                ts_utc,
                (ts_utc AT TIME ZONE 'UTC')::date AS date_key,
                pm10_ugm3,
                pm25_ugm3,
                no2_ugm3,
                o3_ugm3,
                AVG(o3_ugm3) OVER (
                    PARTITION BY city_id
                    ORDER BY ts_utc
                    ROWS BETWEEN 7 PRECEDING AND CURRENT ROW
                ) AS o3_roll8h
            FROM fact_air_hourly
        ),
        daily_agg AS (
            SELECT
                city_id,
                date_key,
                COUNT(*)::smallint AS hours_present,
                CASE WHEN COUNT(pm10_ugm3) >= 18 THEN ROUND(AVG(pm10_ugm3)::numeric, 2) END AS pm10_mean,
                CASE WHEN COUNT(pm25_ugm3) >= 18 THEN ROUND(AVG(pm25_ugm3)::numeric, 2) END AS pm25_mean,
                CASE WHEN COUNT(no2_ugm3)  >= 18 THEN ROUND(AVG(no2_ugm3)::numeric, 2)  END AS no2_mean,
                CASE WHEN COUNT(o3_ugm3)   >= 18 THEN ROUND(MAX(o3_roll8h)::numeric, 2) END AS o3_max8h
            FROM hourly_rolling
            GROUP BY city_id, date_key
        )
        INSERT INTO fact_air_daily (city_id, date_key, pm10_mean, pm25_mean, no2_mean, o3_max8h, hours_present)
        SELECT d.city_id, d.date_key, d.pm10_mean, d.pm25_mean, d.no2_mean, d.o3_max8h, d.hours_present
        FROM daily_agg d
        JOIN dim_date dd ON dd.date_key = d.date_key
        ON CONFLICT (city_id, date_key) DO UPDATE SET
            pm10_mean     = EXCLUDED.pm10_mean,
            pm25_mean     = EXCLUDED.pm25_mean,
            no2_mean      = EXCLUDED.no2_mean,
            o3_max8h      = EXCLUDED.o3_max8h,
            hours_present = EXCLUDED.hours_present;
    """
    with engine.begin() as conn:
        result = conn.execute(text(sql))
        row_count = result.rowcount or 0
        # Keep the materialized view in sync when it exists
        mv_exists = conn.execute(
            text("SELECT to_regclass('public.mv_o3_daily_max8h') IS NOT NULL")
        ).scalar()
        if mv_exists:
            conn.execute(text("REFRESH MATERIALIZED VIEW mv_o3_daily_max8h"))
    return int(row_count)
