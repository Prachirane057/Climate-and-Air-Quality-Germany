"""Verify PostgreSQL row counts, audit tables, and confirm idempotency."""

from __future__ import annotations

from sqlalchemy import text

from src.load.db import get_engine


def main() -> None:
    engine = get_engine()
    tables = [
        "dim_city",
        "dim_date",
        "fact_weather_daily",
        "fact_air_hourly",
        "fact_air_daily",
        "etl_run_log",
        "dq_results",
    ]
    with engine.connect() as conn:
        print("=== TABLE ROW COUNTS ===")
        for tbl in tables:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar()
            print(f"{tbl:22s}: {cnt:,}")

        print("\n=== LATEST DQ SUMMARY ===")
        rows = conn.execute(
            text(
                """
                SELECT severity, passed, COUNT(*)
                FROM dq_results
                WHERE run_id = (SELECT MAX(run_id) FROM dq_results)
                GROUP BY severity, passed
                ORDER BY severity, passed DESC
                """
            )
        ).fetchall()
        for sev, passed, cnt in rows:
            print(f"severity={sev:5s} passed={str(passed):5s} count={cnt}")

        print("\n=== RECENT ETL RUNS ===")
        runs = conn.execute(
            text(
                """
                SELECT run_id, pipeline_step, status, rows_extracted, rows_loaded
                FROM etl_run_log
                ORDER BY run_id DESC
                LIMIT 10
                """
            )
        ).fetchall()
        for r in runs:
            print(r)


if __name__ == "__main__":
    main()
