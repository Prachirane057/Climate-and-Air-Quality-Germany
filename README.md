# Climate and Air Quality Germany (2015–2025)

End-to-end environmental data engineering and analytics capstone covering all **16 German federal state capitals** using the free **Open-Meteo** APIs, **PostgreSQL**, **Prefect**, **pytest**, and **Streamlit (Plotly)**.

> **Source: Open-Meteo.com** (licensed CC BY 4.0) · No API key required · Streamlit reads strictly from PostgreSQL.

## Objectives & Business Use Cases
1. **Heatwave Calendar** — Identify every heatwave (≥ 3 consecutive days with `temp_max_c ≥ 30 °C`) using gaps-and-islands SQL with start date, end date, length, and peak temperature.
2. **Warming Trends** — Estimate linear temperature slopes per decade (`REGR_SLOPE`) and compare 2015–2019 vs 2020–2025 per city (with explicit WMO 30-year climate caveat).
3. **City Comparison** — Rank all 16 cities on hot days, summer days, frost days, rainfall, sunshine, diurnal range, PM2.5, and combined z-score burden.
4. **Air Quality Alerts** — Track daily PM2.5 exceedances above the WHO 24h guideline (15 µg/m³) and 8-hour rolling ozone peaks (`o3_max8h`).
5. **Weather vs Pollution** — Quantify `CORR(wind_max_kmh, pm10_mean)`, compare rain days (>1 mm) vs dry days (≤1 mm), and compare ozone on hot (≥30 °C) vs cool (<25 °C) days.

## Repository Structure
```text
.
├── .env.example                 # PostgreSQL connection template (.env is git-ignored)
├── .streamlit/config.toml       # Streamlit light minimalist theme
├── docker-compose.yml           # PostGIS / PostgreSQL 16 local container option
├── requirements.txt             # Python dependencies
├── sql/
│   ├── 01_schema.sql            # Star schema + etl_run_log + dq_results
│   ├── 02_indexes.sql           # Indexes + mv_o3_daily_max8h materialized view
│   └── 03_analysis_queries.sql  # All 16 analytical SQL queries
├── src/
│   ├── config.py                # 16 state capitals, API endpoints, thresholds
│   ├── extract/openmeteo_client.py  # Request budget, 1s sleep, 429 backoff
│   ├── transform/weather.py     # Weather parser (s -> h) + dim_date builder
│   ├── transform/air_quality.py # Hourly AQ parser (UTC + negative guard)
│   ├── load/db.py               # COPY staging, ON CONFLICT upserts, SQL mart rebuild
│   ├── quality/checks.py        # 14 SQL DQ rules (ERROR halts mart load)
│   ├── pipeline.py              # Prefect flow (retries=3, max 2 workers) & CLI
│   └── benchmark_query11.py     # EXPLAIN ANALYZE before/after proof generator
├── app/
│   ├── Home.py                  # Overview KPIs, Germany map, Top 20 hottest days
│   ├── db.py                    # Cached SQL-only query layer (@st.cache_data)
│   ├── style.py                 # Modern CSS theme, KPI cards, attribution footer
│   └── pages/                   # 6 additional interactive analysis pages
├── tests/test_transform.py      # 13 pytest unit & hand-calculated math tests
├── docs/                        # ER diagram, data dictionary, SQL doc, report
└── data/raw/                    # Git-ignored raw Open-Meteo JSON cache
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure PostgreSQL
Copy `.env.example` to `.env` and set your PostgreSQL credentials:
```bash
cp .env.example .env
```
Or launch PostgreSQL via Docker:
```bash
docker compose up -d
```

### 3. Run the One-Command Pipeline
```bash
# Full extract -> transform -> load -> 14 DQ checks -> SQL mart rebuild
python -m src.pipeline --mode full

# Incremental refresh (last 10 days for revised observations)
python -m src.pipeline --mode incremental

# Rebuild database strictly from cached data/raw/ JSON files (zero API calls)
python -m src.pipeline --mode full --skip-extract
```

### 4. Run Tests & Query Benchmark
```bash
pytest -v
python -m src.benchmark_query11
```

### 5. Launch the Streamlit Application
```bash
streamlit run app/Home.py
```

### Neon setup

The Neon CLI can link the existing project and production branch:

```bash
neon init -y --org-id org-wild-feather-98614824 --project-id wispy-water-76104042 --branch production --services postgres
neon deploy
```

`neon init` pulls `DATABASE_URL` and `DATABASE_URL_UNPOOLED` into `.env`.
For Streamlit Community Cloud, add the pooled Neon URL as the top-level
`DATABASE_URL` secret in Settings → Secrets. The app uses SQLAlchemy with
`psycopg2-binary`; pooled URLs should use `sslmode=require`.

## Engineering Highlights
- **Raw layer & replayability:** Every API response is persisted to `data/raw/openmeteo/` first so the warehouse rebuilds without re-hitting Open-Meteo.
- **Idempotency:** All writes use `INSERT ... ON CONFLICT`; hourly air quality uses PostgreSQL `COPY` into a temp staging table before upsert.
- **SQL-only derived mart:** `fact_air_daily` is rebuilt inside a single PostgreSQL transaction from `fact_air_hourly` (18/24-hour completeness threshold).
- **Data-quality gate:** 14 SQL rules logged to `dq_results`; any failed `ERROR` rule stops mart refresh.
- **App isolation:** Streamlit never calls any external API and caches queries via `@st.cache_data`.
