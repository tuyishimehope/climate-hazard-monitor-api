"""Open-Meteo client. Every request is checked against the daily budget and logged."""

import logging
import time
from collections.abc import Mapping
from datetime import UTC, date, datetime

import httpx

from app.core.config import settings
from app.service.quota.service import call_weight, ensure_budget, record_call

log = logging.getLogger(__name__)

VARIABLE = "precipitation_sum"
TIMEZONE = "Africa/Kigali"
FORECAST_DAYS = 1

DailyRain = dict[str, float | None]  # {"2026-11-24": 12.3, ...}


async def fetch_daily_rain(
    lat: float,
    lon: float,
    *,
    source: str,
    past_days: int = 7,
    client: httpx.AsyncClient | None = None,
) -> DailyRain:
    """Recent days from the forecast API. Raises on any failure."""
    params = {"past_days": past_days, "forecast_days": FORECAST_DAYS}
    return await _get_daily(
        settings.OPEN_METEO_URL,
        lat,
        lon,
        params,
        days=past_days + FORECAST_DAYS,
        source=source,
        client=client,
    )


async def fetch_archive_rain(
    lat: float,
    lon: float,
    start: date,
    end: date,
    *,
    client: httpx.AsyncClient | None = None,
) -> DailyRain:
    """Days `start`..`end` (inclusive) from the historical archive. Raises on any failure."""
    params = {"start_date": start.isoformat(), "end_date": end.isoformat()}
    return await _get_daily(
        settings.OPEN_METEO_ARCHIVE_URL,
        lat,
        lon,
        params,
        days=(end - start).days + 1,
        source="archive",
        client=client,
    )


async def _get_daily(
    url: str,
    lat: float,
    lon: float,
    extra_params: Mapping[str, str | int],
    *,
    days: int,
    source: str,
    client: httpx.AsyncClient | None,
) -> DailyRain:
    params: dict[str, str | int | float] = {
        "latitude": lat,
        "longitude": lon,
        "daily": VARIABLE,
        "timezone": TIMEZONE,
        **extra_params,
    }
    weight = call_weight(days, 1)
    ensure_budget(weight)

    own_client = client is None
    client = client or httpx.AsyncClient(timeout=10.0)
    called_at = datetime.now(UTC)
    started = time.perf_counter()
    status_code: int | None = None
    try:
        log.info("open-meteo call source=%s lat=%s lon=%s", source, lat, lon)
        response = await client.get(url, params=params)
        status_code = response.status_code
        response.raise_for_status()
        daily = response.json()["daily"]
        return dict(zip(daily["time"], daily[VARIABLE], strict=True))
    finally:
        record_call(
            source=source,
            called_at=called_at,
            status_code=status_code,
            weight=weight,
            duration_ms=round((time.perf_counter() - started) * 1000),
        )
        if own_client:
            await client.aclose()
