"""Daily rain per district since 1991, copied from Open-Meteo's archive.

- `load` fills a district once (a one-off command; it resumes if stopped).
- `top_up` runs on each request and fetches only the days added since, so
  history stays current without a scheduled job.

The archive's newest days are model estimates that get replaced by final
data within about a week, so `top_up` re-fetches the last REVISED_DAYS days.
"""

import asyncio
import logging
from datetime import date, datetime, timedelta, timezone

import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.service.quota.service import QuotaExceededError
from app.service.rain_archive import crud
from app.service.rainfall.client import fetch_archive_rain
from app.service.rainfall.districts import DISTRICTS

log = logging.getLogger(__name__)

ARCHIVE_START = date(1991, 1, 1)
REVISED_DAYS = 7
LOCAL_TZ = timezone(timedelta(hours=2))  # Africa/Kigali, no daylight saving


class ArchiveNotLoadedError(Exception):
    """No rain history is stored for this district yet."""


def yesterday(now: datetime) -> date:
    """The last full day in Kigali."""
    return now.astimezone(LOCAL_TZ).date() - timedelta(days=1)


def read(session: Session, district: str) -> dict[date, float | None]:
    return crud.read(session, district)


async def load(
    session: Session,
    district: str,
    until: date,
    *,
    pause_seconds: float = 0,
    client: httpx.AsyncClient | None = None,
) -> int:
    """Fetch every day not stored yet, one calendar year per request.

    Returns the number of days stored.
    """
    last = crud.last_day(session, district)
    start = ARCHIVE_START if last is None else last + timedelta(days=1)
    stored = 0
    for i, (chunk_start, chunk_end) in enumerate(year_chunks(start, until)):
        if i and pause_seconds:
            await asyncio.sleep(pause_seconds)
        stored += await _fetch_and_store(
            session, district, chunk_start, chunk_end, client
        )
        log.info("loaded rain archive district=%s until=%s", district, chunk_end)
    return stored


async def top_up(
    session: Session,
    district: str,
    until: date,
    client: httpx.AsyncClient | None = None,
) -> date:
    """Make sure days up to `until` are stored. Returns the last stored day.

    Raises ArchiveNotLoadedError if `load` never ran for this district. If
    Open-Meteo fails, the error is logged and stored data is used as it is.
    """
    last = crud.last_day(session, district)
    if last is None:
        raise ArchiveNotLoadedError(district)
    if last >= until:
        return last

    start = max(ARCHIVE_START, last - timedelta(days=REVISED_DAYS))
    try:
        await _fetch_and_store(session, district, start, until, client)
    except httpx.HTTPError, QuotaExceededError:
        log.warning("rain archive top-up failed district=%s", district, exc_info=True)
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
    district: str,
    start: date,
    end: date,
    client: httpx.AsyncClient | None,
) -> int:
    lat, lon = DISTRICTS[district]
    raw = await fetch_archive_rain(lat, lon, start, end, client=client)
    days = {date.fromisoformat(day): mm for day, mm in raw.items()}
    crud.replace_range(session, district, start, end, days)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()  # a concurrent request stored the same days first
    return len(days)
