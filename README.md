<div align="center">

# Climate Hazard Monitor API

**Drought, heavy-rainfall and river flood levels for every district in Rwanda.** Each level is computed from decades of daily climate data, and its full history is public.

[![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Data](https://img.shields.io/badge/Data-Open--Meteo_%C2%B7_GloFAS-F28C28)](https://open-meteo.com/)

[Quick start](#quick-start) · [Hazards](#hazards) · [API](#api) · [Data](#data-and-the-archive) · [Configuration](#configuration) · [Development](#development)

</div>

---

Climate Hazard Monitor tells you whether a district in Rwanda is in a drought, has had heavy rain, or has a river close to flooding. It also shows how often that happened in the past. Each hazard has a level (`normal`, `watch`, `warning` or `unknown`), the numbers behind it, and the rule that produced it in plain words. A small web page at `/` lets you tick districts and compare them.

Levels are worked out from local copies of daily rain since 1991 and river discharge since 1997, downloaded once from [Open-Meteo](https://open-meteo.com/). After that, each request fetches only the days added since, so no scheduled job is needed and the API runs comfortably on a free tier.

> [!IMPORTANT]
> These are not official warnings. Thresholds are uncalibrated, and the river model covers large rivers only, not flash floods or urban flooding. For official forecasts, see [Meteo Rwanda](https://www.meteorwanda.gov.rw/).

> [!NOTE]
> You need Python 3.14 and PostgreSQL. Docker Compose provides PostgreSQL. The tests need neither: they use an in-memory SQLite database.

## Quick start

```bash
git clone git@github.com:tuyishimehope/climate-hazard-monitor-api.git
cd climate-hazard-monitor-api
cp .env.example .env                                  # set POSTGRES_PASSWORD and SECRET_KEY
docker compose up -d --build                          # PostgreSQL + API; migrations run on start
docker compose exec api python -m app.jobs.load_archive gasabo nyarugenge   # ~45 min
curl http://localhost:8000/api/v1/hazards/drought/gasabo
```

Open <http://localhost:8000/> for the district page and <http://localhost:8000/docs> for the interactive API docs. Set `API_PORT` to use another host port. To run without Docker, see [Development](#development).

A district answers `503` until its history is loaded; the response names the command to run.

## Hazards

| Hazard | Measured on | Watch | Warning | Current level |
| --- | --- | --- | --- | --- |
| **Drought** | Rain over the last 30 days, ranked against the same 30 days in 1991–2020 | At most 20% of those years were as dry | At most 10% | The 30 days ending yesterday |
| **Heavy rainfall** | Total rain over 3 days | 50 mm or more | 100 mm or more | The 3 days ending yesterday |
| **River flood** | Daily GloFAS river discharge, against the river's own 1997–2025 yearly peaks | At or above the 2-year flow | At or above the 5-year flow | Highest of the next 7 forecast days |

A level is `unknown` whenever data is missing; the API never guesses.

<details>
<summary><b>Drought: why rank instead of a fixed amount</b></summary>

<br />

Little rain is normal in the dry season (about June to August), so a fixed rule such as "under 20 mm in 30 days" flagged a drought every year. Instead, the last 30 days are compared with the same 30 days in each year of 1991–2020, the WMO standard climate period:

```text
percentile = share of 1991–2020 years that were as dry or drier
```

When a normal year gets under 20 mm in that window, no drought is flagged: a shortfall in the dry season says nothing. Fewer than 25 complete baseline years gives `unknown`. Full rule: [specs/drought.md](specs/drought.md).

</details>

<details>
<summary><b>River flood: return periods per river</b></summary>

<br />

Each district is read at one GloFAS cell (about 5 km), the one with the highest mean discharge inside the district. Lake Kivu is excluded; Nyarugenge uses the neighbouring Nyabarongo cell. The points are in `RIVER_POINTS` in [app/service/districts.py](app/service/districts.py).

Thresholds come from that river's highest daily flow in each year 1997–2025:

| Threshold | How it is computed | Meaning |
| --- | --- | --- |
| 2-year flow (watch) | Median of the yearly peaks | Reached about every other year |
| 5-year flow (warning) | 80th percentile of the yearly peaks | Reached about one year in five |

Twenty-nine years are too few to estimate a 20-year flow, so the rule stops at 5. The current level uses the ensemble median forecast, fetched at most once a day per district and kept in memory. As a check, Nyarugenge (Nyabarongo) gives a warning from 21 April to 6 May 2020, the time of the Nyabarongo floods. It misses the 2–3 May 2023 floods in Rubavu: those were flash floods on small, steep rivers, and the model shows no rise there. Full rule: [specs/flood.md](specs/flood.md).

</details>

## Architecture

```mermaid
flowchart LR
    Page[District page /] --> API[FastAPI app]
    Client[API clients] --> API
    API --> DB[(PostgreSQL)]
    API -->|top-up: new days only| Archive[Open-Meteo archive API]
    API -->|top-up and 7-day forecast| Flood[Open-Meteo flood API · GloFAS]
    Loader[python -m app.jobs.load_archive] -->|one-off history| Archive
    Loader --> Flood
    Loader --> DB
```

One FastAPI process serves the API, the docs and the static page. Hazard routes in `app/api/v1` call services in `app/service`. Each hazard has the same three parts: a pure `rule.py` (no database, network or clock, so it is easy to test), a `schema.py` for responses, and a `service.py` that reads the archive and applies the rule. Every Open-Meteo request goes through one client that checks the daily budget and logs the call.

<details>
<summary><b>Project structure</b></summary>

<br />

```text
app/
├── api/
│   ├── deps.py            District and history-range parameters shared by hazard routes
│   ├── errors.py          503 when a district's history isn't loaded
│   └── v1/                Routes: drought, rainfall, flood, districts, auth_session, auth_tokens, admin
├── core/                  Settings, Swagger page, no-cache static files
├── db/                    Engine, session and model registry for Alembic
├── jobs/                  One-off and maintenance commands (load_archive, purge_api_calls)
├── model/                 SQLAlchemy models
└── service/
    ├── archive/           Daily series store: one-off load and request-time top-up
    ├── auth/              Accounts and cookie sessions
    ├── auth_tokens/       JWT access tokens and rotating refresh tokens
    ├── drought/           Drought rule, schemas and service
    ├── flood/             River flood rule, schemas and service
    ├── quota/             Open-Meteo budget check and call log
    ├── rainfall/          Heavy rainfall rule, schemas and service
    ├── districts.py       30 districts: centroids, provinces, river points
    └── open_meteo.py      The one Open-Meteo client
alembic/                   Database migrations (v1 … v9)
specs/                     Hazard rules and the API quota design
static/                    District page (HTML, CSS, JS; no build step)
tests/                     pytest suite on in-memory SQLite
```

</details>

## Tech stack

| Layer | Tool |
| --- | --- |
| Web framework | FastAPI, Uvicorn, Pydantic 2, pydantic-settings |
| Database | PostgreSQL 18, SQLAlchemy 2 with psycopg 3 |
| Migrations | Alembic |
| Outbound HTTP | HTTPX (async) |
| Auth | PyJWT (HS256), pwdlib with Argon2 |
| Web page | Plain HTML, CSS and JavaScript |
| Lint and types | Ruff, mypy (strict) |
| Tests | pytest |
| Container | Docker, Docker Compose |

## API

Hazard endpoints are public: no account is needed to see current levels or history.

| Method | Endpoint | Auth | Result |
| --- | --- | --- | --- |
| `GET` | `/api/v1/districts` | | The 30 districts grouped by province |
| `GET` | `/api/v1/hazards/drought/{district}` | | Current drought level |
| `GET` | `/api/v1/hazards/drought/{district}/history` | | One drought level per day |
| `GET` | `/api/v1/hazards/rainfall/{district}` | | Current heavy rainfall level |
| `GET` | `/api/v1/hazards/rainfall/{district}/history` | | One rainfall level per day |
| `GET` | `/api/v1/hazards/flood/{district}` | | Forecast peak and level for the next 7 days |
| `GET` | `/api/v1/hazards/flood/{district}/history` | | One river discharge and level per day |
| `POST` | `/api/v1/auth_session/signup` | | JSON `email`, `password`, `confirm_password`, optional `first_name`, `last_name` |
| `POST` | `/api/v1/auth_session/login` | | JSON `email`, `password`; sets an HttpOnly `session_id` cookie (7 days) |
| `POST` | `/api/v1/auth_session/logout` | Cookie | Ends the session |
| `GET` | `/api/v1/auth_session/me` | Cookie | The signed-in user |
| `POST` | `/api/v1/auth_tokens/login` | | Form fields `username` (the email) and `password`; returns an access and refresh token |
| `POST` | `/api/v1/auth_tokens/refresh` | | JSON `refresh_token`; returns a new pair. Each refresh token works once |
| `POST` | `/api/v1/auth_tokens/logout` | | JSON `refresh_token`; revokes it |
| `GET` | `/api/v1/auth_tokens/me` | Bearer | The signed-in user |
| `GET` | `/api/v1/admin/api-usage` | None yet | Open-Meteo calls per day; see [Open-Meteo usage](#open-meteo-usage) |

`{district}` is a lowercase district name such as `gasabo` or `nyarugenge`. History takes optional `start` and `end` dates: by default the last 90 days, at most 366 days per request, from 1991-01-01 to yesterday. Flood history before 1997 is `unknown`.

There are two ways to sign in. Browsers use the cookie session (`auth_session`). Mobile apps and scripts use tokens (`auth_tokens`): a 15-minute access token sent as `Authorization: Bearer <token>`, and a 7-day refresh token that is replaced on each use.

<details>
<summary><b>Example requests</b></summary>

<br />

```bash
# Current levels
curl http://localhost:8000/api/v1/hazards/drought/gasabo
curl http://localhost:8000/api/v1/hazards/flood/nyarugenge

# History for a date range
curl "http://localhost:8000/api/v1/hazards/flood/nyarugenge/history?start=2020-04-01&end=2020-05-31"
curl "http://localhost:8000/api/v1/hazards/rainfall/gasabo/history"      # last 90 days

# Sign in with tokens and keep the access token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth_tokens/login \
  -d 'username=you@example.com' -d 'password=your-password' \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/auth_tokens/me
```

A flood status response, shortened:

```json
{
  "district": "nyarugenge",
  "day": "2026-11-29",
  "discharge_m3s": 201.3,
  "level": "normal",
  "watch_m3s": 541.0,
  "warning_m3s": 682.9,
  "river_lat": -2.075,
  "river_lon": 30.075,
  "data_until": "2026-11-28",
  "forecast": [{ "day": "2026-11-29", "discharge_m3s": 201.3, "level": "normal" }],
  "rule": "Daily river discharge compared with the highest flow of each year 1997-2025 …",
  "disclaimer": "Not an official warning. …"
}
```

Every hazard response carries `rule`, `disclaimer` and `data_until`, the last day of stored data.

</details>

<details>
<summary><b>Status codes</b></summary>

<br />

| Code | When |
| --- | --- |
| 401 | Not signed in, wrong credentials, or an invalid, expired or reused token |
| 404 | Unknown district |
| 409 | Email already registered |
| 422 | Invalid body, or a history range that is reversed, longer than 366 days, before 1991 or after yesterday |
| 503 | The district's history isn't loaded yet; the message names the `load_archive` command to run |

If Open-Meteo is down or the daily budget is spent, hazard endpoints still answer from stored data, and `data_until` shows how current it is. A flood forecast that can't be fetched gives `unknown`.

</details>

## Data and the archive

| Series | Source | From | Sampled at |
| --- | --- | --- | --- |
| `rain` | Open-Meteo historical weather API, daily `precipitation_sum` | 1991-01-01 | District centroid |
| `discharge` | Open-Meteo flood API (GloFAS), daily `river_discharge` | 1997-01-01 | District river point |
| Flood forecast | Open-Meteo flood API, `river_discharge_median`, 7 days | Today | District river point |

Both series are stored in one table, `daily_archive` (district, variable, day, value). They are loaded once by a command, then kept current by requests:

```bash
python -m app.jobs.load_archive                        # both series, all 30 districts
python -m app.jobs.load_archive gasabo huye            # only these districts
python -m app.jobs.load_archive --series discharge     # only river discharge
```

- **Loading** fetches one calendar year per request and pauses 20 seconds between requests, to stay under Open-Meteo's 5,000 calls an hour. Re-running is safe: it continues from the last stored day.
- **Cost:** a district costs about 950 calls for rain and 780 for discharge. The daily budget covers about four districts of both, so all 30 take about a week. When the budget runs out the command stops; run it again the next day.
- **Top-up:** after loading, each request fetches only the days since the last stored day. The newest days are model estimates that get revised, so the last 7 days are fetched again.

## Open-Meteo usage

Every Open-Meteo request is logged to `api_calls` with its weight: Open-Meteo counts a request over more than 14 days as several calls. Once today's weight reaches `OPEN_METEO_DAILY_BUDGET` (8,000 of the 10,000 free daily calls), new requests are refused until the next UTC day.

```bash
curl "http://localhost:8000/api/v1/admin/api-usage?start=2026-11-01&end=2026-11-26&source=archive_rain"
python -m app.jobs.purge_api_calls       # delete log rows older than 180 days; run daily
```

Sources are `archive_rain`, `archive_discharge` and `flood_forecast` (calls before the flood release are logged as `archive`). The design is in [specs/api_quota.md](specs/api_quota.md).

> [!WARNING]
> `/api/v1/admin/*` has no authentication yet. Do not expose it publicly.

## Configuration

Settings are read from the environment and `.env` by [app/core/config.py](app/core/config.py). Copy `.env.example` to start.

| Variable | Default | Description |
| --- | --- | --- |
| `NAME` | *required* | API title |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | *required* | Database name and credentials; Docker Compose also creates the database with them |
| `POSTGRES_HOST` | `localhost` | Database host. Docker Compose sets it to `db` for the API container |
| `POSTGRES_PORT` | `5432` | Database port |
| `SECRET_KEY` | *required* | Signs JWT access tokens; at least 32 characters. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `ACCESS_TOKEN_TTL_MINUTES` | `15` | Access token lifetime |
| `REFRESH_TOKEN_TTL_DAYS` | `7` | Refresh token lifetime |
| `RAIN_WATCH_MM`, `RAIN_WARNING_MM` | `50`, `100` | Heavy rainfall thresholds over 3 days |
| `DROUGHT_WATCH_PERCENTILE`, `DROUGHT_WARNING_PERCENTILE` | `20`, `10` | Drought thresholds: share of baseline years as dry or drier |
| `DROUGHT_DRY_SEASON_MM` | `20` | Below this normal 30-day total, no drought is flagged |
| `OPEN_METEO_DAILY_BUDGET` | `8000` | Daily call weight the API may spend |
| `OPEN_METEO_DAILY_LIMIT`, `OPEN_METEO_MONTHLY_LIMIT` | `10000`, `300000` | Open-Meteo's free-tier limits, shown in the usage report |
| `OPEN_METEO_ARCHIVE_URL` | Open-Meteo archive API | Historical weather endpoint |
| `OPEN_METEO_FLOOD_URL` | Open-Meteo flood API | River discharge endpoint |

Docker Compose also reads `API_PORT` (host port, default `8000`) and `UVICORN_ARGS` (default `--reload`; set it to empty in production).

## Development

Without Docker for the API (PostgreSQL can still run in Compose):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .                       # the app and its dependencies
pip install --group dev                # ruff, mypy, pytest (needs pip 25.1 or newer)
cp .env.example .env                   # set POSTGRES_PASSWORD and SECRET_KEY
docker compose up -d --wait db         # PostgreSQL on localhost:5432
alembic upgrade head
```

Day-to-day commands, from the repository root:

```bash
uvicorn app.main:app --reload          # http://localhost:8000
ruff format . && ruff check .          # format and lint
mypy app                               # type check (strict)
pytest -q                              # tests, on in-memory SQLite
```

Tests stub the Open-Meteo budget check and call log, and fake Open-Meteo's responses, so they make no network calls.

New migration (revisions are numbered `vN`):

```bash
alembic revision --autogenerate --rev-id v10 -m "describe change"
# → alembic/versions/v10_describe_change.py
```

<details>
<summary><b>Adding a hazard</b></summary>

<br />

1. Write the rule as pure functions in `app/service/<hazard>/rule.py`, with tests that need no database.
2. Add `schema.py` (a day, a report, a status and a history model) and `service.py` that reads the archive with `archive.read` and keeps it current with `archive.top_up`.
3. If it needs a new daily series, add a `Series` in [app/service/archive/service.py](app/service/archive/service.py); `load_archive` picks it up.
4. Add the router in `app/api/v1/<hazard>/router.py`, using `District`, `HistoryRange` and `DbSession` from `app/api/deps.py`, and include it in `app/main.py`.
5. Add an entry to `HAZARDS` in `static/app.js` and a radio button in `static/index.html`.
6. Write the rule down in `specs/<hazard>.md`.

</details>

<details>
<summary><b>Troubleshooting</b></summary>

<br />

| Symptom | Likely cause |
| --- | --- |
| `503 … history for <district> isn't loaded yet` | Run the `load_archive` command the message gives |
| The API won't start: `SECRET_KEY` validation error | `SECRET_KEY` is empty or shorter than 32 characters |
| `relation "daily_archive" does not exist` | Migrations not applied: run `alembic upgrade head` |
| `load_archive` stops with "daily budget reached" | Today's Open-Meteo budget is spent; run it again tomorrow and it continues |
| `load_archive` logs `ConnectTimeout` and skips a district | A network drop; run it again and it continues from the last stored day |
| `data_until` is older than yesterday | Open-Meteo failed or the budget is spent; stored data is served until the next successful top-up |
| The page shows an old version after a deploy | Shouldn't happen (static files are sent with `Cache-Control: no-cache`); hard-reload once |

</details>

## Data sources and attribution

- Weather data by [Open-Meteo.com](https://open-meteo.com/), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- River discharge from [GloFAS](https://global-flood.emergency.copernicus.eu/), the Copernicus Emergency Management Service's Global Flood Awareness System, served through Open-Meteo's flood API.
- District centroids computed from [geoBoundaries](https://www.geoboundaries.org/) RWA ADM2 boundaries (source: Open Data Rwanda, CC BY 4.0).

## Contributing

1. Branch from `main`.
2. Run `ruff format .`, `ruff check .`, `mypy app` and `pytest -q` before pushing.
3. Add an Alembic migration for any model change, and keep this README's routes and settings in step with the code.
4. Open a pull request saying what changed and why. There is no CI yet, so reviewers run the checks.

## License

No license is included yet, so all rights are reserved. Data from Open-Meteo is under CC BY 4.0 and must stay attributed.
