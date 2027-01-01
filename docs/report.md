# Capstone Insights Report — Climate and Air Quality Germany

> **Source: Open-Meteo.com** (licensed CC BY 4.0). All statistics below are queried directly from PostgreSQL.

## 1. Warehouse Scale
| Table | Rows |
| :--- | :--- |
| `fact_weather_daily` | 64,288 |
| `fact_air_hourly` | 479,616 |
| `fact_air_daily` (SQL-derived, ≥18/24h rule) | 19,984 |

## 2. Headline Climate & Air Quality Findings
- **Hottest day recorded (2015–2025):** 39.4 °C in Mainz on 2019-06-30
- **Total heatwaves detected (≥3 consecutive days ≥30 °C):** 200
- **Cleanest city (avg daily PM2.5):** Kiel (7.96 µg/m³)
- **Highest PM2.5 city (avg daily PM2.5):** Düsseldorf (10.43 µg/m³)

### Top 3 Observed Linear Warming Rates (2015–2025)
- **Munich**: +1.020 °C/decade
- **Stuttgart**: +0.916 °C/decade
- **Düsseldorf**: +0.830 °C/decade

## 3. Data-Quality Audit Summary
- Latest run: **14/14 rules passed**, **0 ERROR failures**.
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
