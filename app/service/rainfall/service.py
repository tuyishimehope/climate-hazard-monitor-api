"""Heavy rainfall status and history, computed from the stored rain archive."""

from collections.abc import Mapping
from datetime import date, datetime, timedelta

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.service.archive import service as archive
from app.service.rainfall import risk
from app.service.rainfall.schema import (
    RainfallDay,
    RainfallHistory,
    RainfallReport,
    RainfallStatus,
)

WINDOW_DAYS = 3
DISCLAIMER = (
    "Not an official warning. Thresholds are uncalibrated. "
    "Official forecasts: Meteo Rwanda."
)


async def get_status(
    session: Session,
    district: str,
    now: datetime,
    client: httpx.AsyncClient | None = None,
) -> RainfallStatus:
    day = archive.yesterday(now)
    data_until = await archive.top_up(session, archive.RAIN, district, day, client)
    rain = archive.read(session, archive.RAIN, district)
    report = _report(district, data_until)
    return RainfallStatus(**report.model_dump(), **_assess(rain, day).model_dump())


async def get_history(
    session: Session,
    district: str,
    start: date,
    end: date,
    now: datetime,
    client: httpx.AsyncClient | None = None,
) -> RainfallHistory:
    data_until = await archive.top_up(
        session, archive.RAIN, district, archive.yesterday(now), client
    )
    rain = archive.read(session, archive.RAIN, district)
    days = [
        _assess(rain, start + timedelta(days=i)) for i in range((end - start).days + 1)
    ]
    report = _report(district, data_until)
    return RainfallHistory(**report.model_dump(), days=days)


def _assess(rain: Mapping[date, float | None], day: date) -> RainfallDay:
    total = risk.rain_total(rain, risk.window(day, WINDOW_DAYS))
    level = risk.classify(total, settings.RAIN_WATCH_MM, settings.RAIN_WARNING_MM)
    return RainfallDay(day=day, rain_mm=rain.get(day), rain_total_mm=total, level=level)


def _report(district: str, data_until: date) -> RainfallReport:
    return RainfallReport(
        district=district,
        window_days=WINDOW_DAYS,
        rule=risk.rule_text(
            WINDOW_DAYS, settings.RAIN_WATCH_MM, settings.RAIN_WARNING_MM
        ),
        disclaimer=DISCLAIMER,
        data_until=data_until,
    )
