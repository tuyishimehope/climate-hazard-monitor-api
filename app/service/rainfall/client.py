"""Open-Meteo client. Every request is checked against the daily budget and logged."""

import logging
import time
from datetime import UTC, date, datetime

import httpx

from app.core.config import settings
from app.service.quota.service import call_weight, ensure_budget, record_call

log = logging.getLogger(__name__)

VARIABLE = "precipitation_sum"
SOURCE = "archive"

DailyRain = dict[str, float | None]  # {"2026-11-24": 12.3, ...}


async def fetch_archive_rain(
    lat: float,
    lon: float,
    start: date,
    end: date,
    *,
    client: httpx.AsyncClient | None = None,
) -> DailyRain:
    """Days `start`..`end` (inclusive) from the historical archive. Raises on any failure."""
    params: dict[str, str | float] = {
        "latitude": lat,
        "longitude": lon,
        "daily": VARIABLE,
        "timezone": "Africa/Kigali",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }
    weight = call_weight((end - start).days + 1, 1)
    ensure_budget(weight)

    own_client = client is None
    client = client or httpx.AsyncClient(timeout=10.0)
    called_at = datetime.now(UTC)
    started = time.perf_counter()
    status_code: int | None = None
    try:
        log.info("open-meteo call source=%s lat=%s lon=%s", SOURCE, lat, lon)
        response = await client.get(settings.OPEN_METEO_ARCHIVE_URL, params=params)
        status_code = response.status_code
        response.raise_for_status()
        daily = response.json()["daily"]
        return dict(zip(daily["time"], daily[VARIABLE], strict=True))
    finally:
        record_call(
            source=SOURCE,
            called_at=called_at,
            status_code=status_code,
            weight=weight,
            duration_ms=round((time.perf_counter() - started) * 1000),
        )
        if own_client:
            await client.aclose()
