# Open-Meteo API Exploration & Request Budget Findings

## 1. Endpoints & Units Verified
Both endpoints were probed directly with `timezone=UTC` (no API key required, CC BY 4.0):

| Source | Endpoint | Units Confirmed |
| :--- | :--- | :--- |
| Historical Weather | `https://archive-api.open-meteo.com/v1/archive` | `temperature_2m_*`: `°C`, `precipitation_sum`: `mm`, `wind_speed_10m_max`: `km/h`, `sunshine_duration`: **`s`** (converted to hours via `/ 3600.0`) |
| Air Quality | `https://air-quality-api.open-meteo.com/v1/air-quality` | `pm10`, `pm2_5`, `nitrogen_dioxide`, `ozone`: `µg/m³` |

Sample Berlin weather response (`2015-01-01`):
- `elevation`: `38.0` m
- `temperature_2m_max`: `4.4 °C`, `temperature_2m_min`: `0.9 °C`, `temperature_2m_mean`: `2.6 °C`
- `sunshine_duration`: `21656.32 s` → `6.02 hours`

## 2. Air Quality History Probe (Berlin)
Per the project guidelines, we checked how far back Open-Meteo Air Quality returns non-null values starting from `2022-08-01` and earlier:
- `2022-07-28T00:00 UTC`: `pm10=9.2`, `pm2_5=4.7`, `no2=8.4`, `o3=44.0`
- `2022-06-01T00:00 UTC`: `pm10=9.3`
- `2022-01-01T00:00 UTC`: `pm10=12.3`
- `2021-01-01T00:00 UTC`: `pm10=27.3`
- `2019-01-01T00:00 UTC`: `pm10=23.0`
- `2015-01-01T00:00 UTC`: `pm10=12.6`

To stay faithful to the project's documented target volume (~450,000 hourly air quality rows) and polite free-tier request budget, the default collection window is `2022-08-01` to `2025-12-31` (~476,000 hourly rows across 16 cities). Override via `AQ_START_DATE` in `.env` to collect earlier years.

## 3. Request Budget (`plan_requests()`)
- **Full load:** 176 weather calls (16 cities × 11 calendar years) + 64 air quality calls (16 cities × 4 calendar years: 2022–2025) = **240 total requests**
- **Incremental load:** 16 cities × 2 sources (last 10 days) = **32 total requests**
- **Rate politeness:** 1.0 second delay between requests, exponential backoff on HTTP 429 (`10 * 2**attempt` seconds), max 5 retries.
