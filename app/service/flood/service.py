"""River flood status and history from GloFAS river discharge.

History and thresholds come from the stored discharge archive. The current
level comes from the GloFAS forecast, fetched at most once a day per
district: GloFAS publishes one forecast a day, so refetching it is waste.
"""

import logging
from collections.abc import Mapping
from datetime import date, datetime, timedelta

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.service import open_meteo
from app.service.archive import service as archive
from app.service.flood import rule
from app.service.flood.schema import FloodDay, FloodHistory, FloodReport, FloodStatus
from app.service.quota.service import QuotaExceededError
from app.service.rainfall.risk import Level

log = logging.getLogger(__name__)

FORECAST_DAYS = 7
FORECAST_VARIABLE = "river_discharge_median"
DISCLAIMER = (
    "Not an official warning. GloFAS is a global model on a 5 km grid: it "
    "covers large rivers only, not flash floods, small streams or urban "
    "flooding. Official forecasts: Meteo Rwanda."
)

# (district, first forecast day) -> forecast. Only today's entries are kept.
_forecasts: dict[tuple[str, date], open_meteo.DailyValues] = {}


async def get_status(
    session: Session,
    district: str,
    now: datetime,
    client: httpx.AsyncClient | None = None,
) -> FloodStatus:
    data_until = await _top_up(session, district, now, client)
    t = rule.thresholds(archive.read(session, archive.DISCHARGE, district))
    today = archive.yesterday(now) + timedelta(days=1)
    forecast = _days(await _forecast(district, today, client), t)
    known = [d for d in forecast if d.discharge_m3s is not None]
    peak = max(
        known,
        key=lambda d: d.discharge_m3s or 0.0,
        default=FloodDay(day=today, discharge_m3s=None, level=Level.UNKNOWN),
    )
    report = _report(district, data_until, t)
    return FloodStatus(**report.model_dump(), **peak.model_dump(), forecast=forecast)


async def get_history(
    session: Session,
    district: str,
    start: date,
    end: date,
    now: datetime,
    client: httpx.AsyncClient | None = None,
) -> FloodHistory:
    data_until = await _top_up(session, district, now, client)
    discharge = archive.read(session, archive.DISCHARGE, district)
    t = rule.thresholds(discharge)
    wanted = (start + timedelta(days=i) for i in range((end - start).days + 1))
    days = _days({day: discharge.get(day) for day in wanted}, t)
    return FloodHistory(**_report(district, data_until, t).model_dump(), days=days)


async def _top_up(
    session: Session, district: str, now: datetime, client: httpx.AsyncClient | None
) -> date:
    return await archive.top_up(
        session, archive.DISCHARGE, district, archive.yesterday(now), client
    )


async def _forecast(
    district: str, today: date, client: httpx.AsyncClient | None
) -> open_meteo.DailyValues:
    """Today's forecast, from the cache when possible. Empty if unavailable."""
    if (district, today) in _forecasts:
        return _forecasts[(district, today)]
    lat, lon = archive.DISCHARGE.points[district]
    try:
        forecast = await open_meteo.fetch_daily(
            settings.OPEN_METEO_FLOOD_URL,
            FORECAST_VARIABLE,
            lat,
            lon,
            today,
            today + timedelta(days=FORECAST_DAYS - 1),
            source="flood_forecast",
            client=client,
        )
    except httpx.HTTPError, QuotaExceededError:
        log.warning("flood forecast failed district=%s", district, exc_info=True)
        return {}
    for key in [key for key in _forecasts if key[1] != today]:
        del _forecasts[key]
    _forecasts[(district, today)] = forecast
    return forecast


def _days(
    discharge: Mapping[date, float | None], t: rule.Thresholds | None
) -> list[FloodDay]:
    return [
        FloodDay(day=day, discharge_m3s=value, level=rule.classify(value, t))
        for day, value in sorted(discharge.items())
    ]


def _report(district: str, data_until: date, t: rule.Thresholds | None) -> FloodReport:
    lat, lon = archive.DISCHARGE.points[district]
    return FloodReport(
        district=district,
        river_lat=lat,
        river_lon=lon,
        watch_m3s=t.watch_m3s if t else None,
        warning_m3s=t.warning_m3s if t else None,
        rule=rule.rule_text(FORECAST_DAYS),
        disclaimer=DISCLAIMER,
        data_until=data_until,
    )
