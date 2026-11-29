"""Drought status and history, computed from the stored rain archive."""

from dataclasses import asdict
from datetime import date, datetime, timedelta

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.service.archive import service as archive
from app.service.drought import rule
from app.service.drought.schema import (
    DroughtDay,
    DroughtHistory,
    DroughtReport,
    DroughtStatus,
)

DISCLAIMER = (
    "Not an official warning. Thresholds are uncalibrated. "
    "Official forecasts: Meteo Rwanda."
)


async def get_status(
    session: Session,
    district: str,
    now: datetime,
    client: httpx.AsyncClient | None = None,
) -> DroughtStatus:
    day = archive.yesterday(now)
    data_until = await archive.top_up(session, archive.RAIN, district, day, client)
    rain = archive.read(session, archive.RAIN, district)
    assessment = rule.assess(rain, day, thresholds())
    report = _report(district, data_until)
    return DroughtStatus(**report.model_dump(), **asdict(assessment))


async def get_history(
    session: Session,
    district: str,
    start: date,
    end: date,
    now: datetime,
    client: httpx.AsyncClient | None = None,
) -> DroughtHistory:
    data_until = await archive.top_up(
        session, archive.RAIN, district, archive.yesterday(now), client
    )
    rain = archive.read(session, archive.RAIN, district)
    t = thresholds()
    days = [
        DroughtDay(**asdict(rule.assess(rain, start + timedelta(days=i), t)))
        for i in range((end - start).days + 1)
    ]
    report = _report(district, data_until)
    return DroughtHistory(**report.model_dump(), days=days)


def thresholds() -> rule.Thresholds:
    return rule.Thresholds(
        watch_percentile=settings.DROUGHT_WATCH_PERCENTILE,
        warning_percentile=settings.DROUGHT_WARNING_PERCENTILE,
        dry_season_mm=settings.DROUGHT_DRY_SEASON_MM,
    )


def _report(district: str, data_until: date) -> DroughtReport:
    return DroughtReport(
        district=district,
        window_days=rule.WINDOW_DAYS,
        rule=rule.rule_text(thresholds()),
        disclaimer=DISCLAIMER,
        data_until=data_until,
    )
