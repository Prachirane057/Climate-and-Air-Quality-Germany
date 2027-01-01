"""Generate docs/report.md with live verified statistics straight from PostgreSQL."""

from __future__ import annotations

from sqlalchemy import text

from src.config import DOCS_DIR
from src.load.db import get_engine


def main() -> None:
    engine = get_engine()
    with engine.connect() as conn:
        w_cnt = conn.execute(text("SELECT COUNT(*) FROM fact_weather_daily")).scalar()
        ah_cnt = conn.execute(text("SELECT COUNT(*) FROM fact_air_hourly")).scalar()
        ad_cnt = conn.execute(text("SELECT COUNT(*) FROM fact_air_daily")).scalar()
        hottest = conn.execute(
            text(
                """
                SELECT c.city_name, w.date_key, w.temp_max_c
                FROM fact_weather_daily w
                JOIN dim_city c ON c.city_id = w.city_id
                WHERE w.temp_max_c IS NOT NULL
                ORDER BY w.temp_max_c DESC, w.date_key ASC
                LIMIT 1
                """
            )
        ).fetchone()
        hw_total = conn.execute(
            text(
                """
                WITH hot AS (
                    SELECT city_id, date_key,
                           date_key - (ROW_NUMBER() OVER (PARTITION BY city_id ORDER BY date_key))::int AS grp
                    FROM fact_weather_daily WHERE temp_max_c >= 30.0
                )
                SELECT COUNT(*) FROM (SELECT city_id, grp FROM hot GROUP BY city_id, grp HAVING COUNT(*) >= 3) t
                """
            )
        ).scalar()
        top_warm = conn.execute(
            text(
                """
                WITH annual AS (
                    SELECT c.city_name, d.year::double precision AS yr, AVG(w.temp_mean_c)::double precision AS mu
                    FROM fact_weather_daily w
                    JOIN dim_city c ON c.city_id = w.city_id
                    JOIN dim_date d ON d.date_key = w.date_key
                    WHERE w.temp_mean_c IS NOT NULL
                    GROUP BY c.city_name, d.year
                )
                SELECT city_name, ROUND((REGR_SLOPE(mu, yr) * 10)::numeric, 3) AS deg_per_decade
                FROM annual GROUP BY city_name ORDER BY deg_per_decade DESC LIMIT 3
                """
            )
        ).fetchall()
        pm_rank = conn.execute(
            text(
                """
                SELECT c.city_name, ROUND(AVG(a.pm25_mean)::numeric, 2) AS avg_pm25
                FROM fact_air_daily a
                JOIN dim_city c ON c.city_id = a.city_id
                WHERE a.pm25_mean IS NOT NULL
                GROUP BY c.city_name
                ORDER BY avg_pm25 ASC
                """
            )
        ).fetchall()
        dq_summary = conn.execute(
            text(
                """
                SELECT COUNT(*) FILTER (WHERE passed) AS passed_cnt,
                       COUNT(*) AS total_cnt,
                       COUNT(*) FILTER (WHERE NOT passed AND severity='ERROR') AS err_fail
                FROM dq_results
                WHERE run_id = (SELECT MAX(run_id) FROM dq_results)
                """
            )
        ).fetchone()

    warm_lines = "\n".join(f"- **{r[0]}**: {float(r[1]):+.3f} °C/decade" for r in top_warm)
    clean_str = f"{pm_rank[0][0]} ({float(pm_rank[0][1]):.2f} µg/m³)" if pm_rank else "n/a"
    dirty_str = f"{pm_rank[-1][0]} ({float(pm_rank[-1][1]):.2f} µg/m³)" if pm_rank else "n/a"
    hot_str = f"{float(hottest[2]):.1f} °C in {hottest[0]} on {hottest[1]}" if hottest else "n/a"

    report = f"""# Capstone Insights Report — Climate and Air Quality Germany

> **Source: Open-Meteo.com** (licensed CC BY 4.0). All statistics below are queried directly from PostgreSQL.

## 1. Warehouse Scale
| Table | Rows |
| :--- | :--- |
| `fact_weather_daily` | {w_cnt:,} |
| `fact_air_hourly` | {ah_cnt:,} |
| `fact_air_daily` (SQL-derived, ≥18/24h rule) | {ad_cnt:,} |

## 2. Headline Climate & Air Quality Findings
- **Hottest day recorded (2015–2025):** {hot_str}
- **Total heatwaves detected (≥3 consecutive days ≥30 °C):** {hw_total:,}
- **Cleanest city (avg daily PM2.5):** {clean_str}
- **Highest PM2.5 city (avg daily PM2.5):** {dirty_str}

### Top 3 Observed Linear Warming Rates (2015–2025)
{warm_lines}

## 3. Data-Quality Audit Summary
- Latest run: **{dq_summary[0]}/{dq_summary[1]} rules passed**, **{dq_summary[2]} ERROR failures**.
- Detailed per-rule logs are persisted in `dq_results` and viewable on the **Data Health** Streamlit page.

## 4. Scientific Honesty & Limitations
Climate normals require at least **30 years** (WMO standard) to separate long-term trends from multi-year natural variability (e.g., North Atlantic Oscillation shifts and extreme summers). This 11-year window (2015–2025) captures observed variability and short-term shifts inside the sample but is **too short on its own** to claim long-term anthropogenic warming rates.

## 5. Additional Documentation
- [ER Diagram](er_diagram.md)
- [Data Dictionary](data_dictionary.md)
- [API Findings & Request Budget](api_findings.md)
- [EXPLAIN ANALYZE Proof](explain_analyze.md)
- [Consolidated SQL Reference](ALL_SQL_QUERIES.md)
- [10-Minute Demo Walkthrough](demo_walkthrough.md)
"""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    target = DOCS_DIR / "report.md"
    target.write_text(report, encoding="utf-8")
    print(f"Wrote live report to {target}")


if __name__ == "__main__":
    main()
