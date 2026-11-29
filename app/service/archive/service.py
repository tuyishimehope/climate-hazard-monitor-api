"""Daily series per district, copied from Open-Meteo and kept in `daily_archive`.

Two series are stored: rain (since 1991) and river discharge (since 1997,
when GloFAS data starts).

- `load` fills a district once (a one-off command; it resumes if stopped).
- `top_up` runs on each request and fetches only the days added since, so
  history stays current without a scheduled job.

The newest days are model estimates that get replaced by final data within
about a week, so `top_up` re-fetches the last REVISED_DAYS days.
"""

import asyncio
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.service import open_meteo
from app.service.archive import crud
from app.service.districts import DISTRICTS, RIVER_POINTS
from app.service.quota.service import QuotaExceededError

log = logging.getLogger(__name__)

REVISED_DAYS = 7
LOCAL_TZ = timezone(timedelta(hours=2))  # Africa/Kigali, no daylight saving


@dataclass(frozen=True)
class Series:
    name: str  # stored in daily_archive.variable
    url: str
    api_variable: str  # Open-Meteo's name for it
    start: date  # first day with data
    points: Mapping[str, tuple[float, float]]  # district -> (lat, lon) to sample


RAIN = Series(
    "rain",
    settings.OPEN_METEO_ARCHIVE_URL,
    "precipitation_sum",
    date(1991, 1, 1),
    DISTRICTS,
)
DISCHARGE = Series(
    "discharge",
    settings.OPEN_METEO_FLOOD_URL,
    "river_discharge",
    date(1997, 1, 1),
    RIVER_POINTS,
)
SERIES = {s.name: s for s in (RAIN, DISCHARGE)}
ARCHIVE_START = min(s.start for s in SERIES.values())


class ArchiveNotLoadedError(Exception):
    """No history of this series is stored for this district yet."""

    def __init__(self, series: Series, district: str) -> None:
        super().__init__(
            f"{series.name.capitalize()} history for {district} isn't loaded yet. "
            f"Run: python -m app.jobs.load_archive --series {series.name} {district}"
        )


def yesterday(now: datetime) -> date:
    """The last full day in Kigali."""
    return now.astimezone(LOCAL_TZ).date() - timedelta(days=1)


def read(session: Session, series: Series, district: str) -> dict[date, float | None]:
    return crud.read(session, district, series.name)


async def load(
    session: Session,
    series: Series,
    district: str,
    until: date,
    *,
    pause_seconds: float = 0,
    client: httpx.AsyncClient | None = None,
) -> int:
    """Fetch every day not stored yet, one calendar year per request.

    Returns the number of days stored.
    """
    last = crud.last_day(session, district, series.name)
    start = series.start if last is None else last + timedelta(days=1)
    stored = 0
    for i, (chunk_start, chunk_end) in enumerate(year_chunks(start, until)):
        if i and pause_seconds:
            await asyncio.sleep(pause_seconds)
        stored += await _fetch_and_store(
            session, series, district, chunk_start, chunk_end, client
        )
        log.info(
            "loaded archive series=%s district=%s until=%s",
            series.name,
            district,
            chunk_end,
        )
    return stored


async def top_up(
    session: Session,
    series: Series,
    district: str,
    until: date,
    client: httpx.AsyncClient | None = None,
) -> date:
    """Make sure days up to `until` are stored. Returns the last stored day.

    Raises ArchiveNotLoadedError if `load` never ran for this district. If
    Open-Meteo fails, the error is logged and stored data is used as it is.
    """
    last = crud.last_day(session, district, series.name)
    if last is None:
        raise ArchiveNotLoadedError(series, district)
    if last >= until:
        return last

    start = max(series.start, last - timedelta(days=REVISED_DAYS))
    try:
        await _fetch_and_store(session, series, district, start, until, client)
    except httpx.HTTPError, QuotaExceededError:
        log.warning(
            "archive top-up failed series=%s district=%s",
            series.name,
            district,
            exc_info=True,
        )
        return last
    return until


def year_chunks(start: date, end: date) -> list[tuple[date, date]]:
    """Split `start`..`end` into ranges that don't cross a new year."""
    chunks = []
    while start <= end:
        chunk_end = min(end, date(start.year, 12, 31))
        chunks.append((start, chunk_end))
        start = chunk_end + timedelta(days=1)
    return chunks


async def _fetch_and_store(
    session: Session,
    series: Series,
    district: str,
    start: date,
    end: date,
    client: httpx.AsyncClient | None,
) -> int:
    lat, lon = series.points[district]
    days = await open_meteo.fetch_daily(
        series.url,
        series.api_variable,
        lat,
        lon,
        start,
        end,
        source=f"archive_{series.name}",
        client=client,
    )
    crud.replace_range(session, district, series.name, start, end, days)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()  # a concurrent request stored the same days first
    return len(days)
