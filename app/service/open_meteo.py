"""Open-Meteo client. Every request is checked against the daily budget and logged."""

import logging
import time
from datetime import UTC, date, datetime

import httpx

from app.service.quota.service import call_weight, ensure_budget, record_call

log = logging.getLogger(__name__)

DailyValues = dict[date, float | None]


async def fetch_daily(
    url: str,
    variable: str,
    lat: float,
    lon: float,
    start: date,
    end: date,
    *,
    source: str,
    client: httpx.AsyncClient | None = None,
) -> DailyValues:
    """One daily `variable` for days `start`..`end` (inclusive). Raises on any failure."""
    params: dict[str, str | float] = {
        "latitude": lat,
        "longitude": lon,
        "daily": variable,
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
        log.info("open-meteo call source=%s lat=%s lon=%s", source, lat, lon)
        response = await client.get(url, params=params)
        status_code = response.status_code
        response.raise_for_status()
        daily = response.json()["daily"]
        return {
            date.fromisoformat(day): value
            for day, value in zip(daily["time"], daily[variable], strict=True)
        }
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
