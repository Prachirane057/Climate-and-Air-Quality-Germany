"""Utility to run EXPLAIN ANALYZE on Query 11 before/after materialized view and save proof."""

from __future__ import annotations

import re

from sqlalchemy import text

from src.config import DOCS_DIR
from src.load.db import get_engine

BEFORE_SQL = """
EXPLAIN ANALYZE
WITH rolling AS (
    SELECT
        city_id,
        (ts_utc AT TIME ZONE 'UTC')::date AS date_key,
        AVG(o3_ugm3) OVER (
            PARTITION BY city_id
            ORDER BY ts_utc
            ROWS BETWEEN 7 PRECEDING AND CURRENT ROW
        ) AS o3_roll8h
    FROM fact_air_hourly
    WHERE o3_ugm3 IS NOT NULL
)
SELECT city_id, date_key, ROUND(MAX(o3_roll8h)::numeric, 2) AS o3_max8h
FROM rolling
GROUP BY city_id, date_key
"""

AFTER_SQL = """
EXPLAIN ANALYZE
SELECT city_id, date_key, o3_max8h
FROM mv_o3_daily_max8h
"""


def _extract_exec_ms(plan_lines: list[str]) -> str:
    for line in reversed(plan_lines):
        m = re.search(r"Execution Time:\s*([0-9.]+\s*ms)", line)
        if m:
            return m.group(1)
    return "n/a"


def main() -> None:
    engine = get_engine()
    with engine.connect() as conn:
        before_lines = [r[0] for r in conn.execute(text(BEFORE_SQL)).fetchall()]
        after_lines = [r[0] for r in conn.execute(text(AFTER_SQL)).fetchall()]

    before_ms = _extract_exec_ms(before_lines)
    after_ms = _extract_exec_ms(after_lines)

    out = f"""# EXPLAIN ANALYZE Performance Proof — Query 11 / 16

Comparing the raw 8-hour rolling ozone window query over `fact_air_hourly` against the indexed materialized view `mv_o3_daily_max8h`.

| Variant | Execution Time |
| :--- | :--- |
| **BEFORE** (raw window scan over `fact_air_hourly`) | **{before_ms}** |
| **AFTER** (indexed materialized view `mv_o3_daily_max8h`) | **{after_ms}** |

## BEFORE Plan
```text
{chr(10).join(before_lines)}
```

## AFTER Plan
```text
{chr(10).join(after_lines)}
```
"""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    target = DOCS_DIR / "explain_analyze.md"
    target.write_text(out, encoding="utf-8")
    print(f"Saved {target}: BEFORE={before_ms}, AFTER={after_ms}")


if __name__ == "__main__":
    main()
