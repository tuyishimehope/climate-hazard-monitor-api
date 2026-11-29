# disaster-management-system-backend

## Setup

```bash
cp .env.example .env                       # set POSTGRES_PASSWORD
docker compose up -d --wait db             # Postgres + PostGIS on localhost:5432
python -m venv .venv && source .venv/bin/activate
pip install -e . && pip install --group dev
alembic upgrade head
python -m app.jobs.load_archive            # once: rain + river discharge (~22 min per district)
uvicorn app.main:app --reload               # page: http://localhost:8000/
curl localhost:8000/api/v1/hazards/drought/gasabo
```

Full stack in Docker (runs migrations on start):

```bash
docker compose up -d --build               # API_PORT=8010 to change host port
docker compose exec api python -m app.jobs.load_archive
```

## Database

Connection comes from `POSTGRES_*` in `.env`. Docker overrides only `POSTGRES_HOST=db`.

New migration: `alembic revision --autogenerate --rev-id v2 -m "describe change"`
→ `alembic/versions/v2_describe_change.py`.

## Rainfall level

Rain total of the 3 days ending yesterday: warning at 100 mm or more, watch at 50 mm.
Thresholds (`RAIN_WATCH_MM`, `RAIN_WARNING_MM`) are uncalibrated placeholders.

## Drought level

The last 30 days of rain ranked against the same 30 days in 1991-2020: warning when at
most 10% of those years were as dry, watch at most 20%. No drought is flagged when a
normal year gets under 20 mm in that window (dry season). Rule: `specs/drought.md`.

## River flood level

GloFAS river discharge at the main river cell of each district, compared with that
river's own 1997-2025 annual maxima: warning at or above the 5-year flow, watch at or
above the 2-year flow. The current level is the highest of the next 7 forecast days
(fetched once a day per district). Large rivers only: no flash floods or urban flooding.
Rule: `specs/flood.md`.

## Data and history (public)

```bash
curl "localhost:8000/api/v1/hazards/drought/gasabo/history?start=2026-01-01&end=2026-03-31"
curl "localhost:8000/api/v1/hazards/rainfall/gasabo/history"   # default: last 90 days
curl "localhost:8000/api/v1/hazards/flood/nyarugenge/history?start=2020-04-01&end=2020-05-31"
```

Levels and history are computed from `daily_archive`: daily rain since 1991 and river
discharge since 1997. `load_archive` fills it once per district; after that each request
fetches only the new days, so no scheduled job is needed to keep data current.
Loading costs ~950 Open-Meteo calls per district for rain and ~780 for discharge (about
4 districts of both per daily budget); re-run the command to continue where it stopped.
All 30 districts take about 7 days. `--series rain|discharge` loads only one.

## Open-Meteo usage

Every Open-Meteo request is logged to `api_calls` with its weight (requests over
14 days count as more than one call). New calls are refused once today's weight
reaches `OPEN_METEO_DAILY_BUDGET` (default 8,000 of the 10,000 free daily calls).

```bash
curl "localhost:8000/api/v1/admin/api-usage?start=2026-11-01&end=2026-11-26&source=archive_rain"
python -m app.jobs.purge_api_calls         # delete rows older than 180 days (run daily)
```

`/api/v1/admin/*` has no authentication yet. Do not expose it publicly.
