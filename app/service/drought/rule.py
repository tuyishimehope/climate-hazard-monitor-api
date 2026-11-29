"""The drought rule. Pure functions: no database, no network, no clock.

Drought means much less rain than normal *for this place and time of year*.
So the last 30 days are compared with the same 30 days in each year of
1991-2020 (the WMO standard climate period), not with a fixed amount:

    percentile = share of those years that were as dry or drier

A low percentile means this is rarer than usual. Ranking against past
years needs no statistics library and is easy to explain.

In the dry season a normal window has almost no rain, so a shortfall says
nothing about drought. When the normal (median) total is below
`dry_season_mm`, the level is normal.
"""

import statistics
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from app.service.rainfall import risk
from app.service.rainfall.risk import Level, rain_total

WINDOW_DAYS = 30
BASELINE_YEARS = range(1991, 2021)
MIN_BASELINE_YEARS = 25  # fewer complete years than this -> unknown


@dataclass(frozen=True)
class Thresholds:
    watch_percentile: float
    warning_percentile: float
    dry_season_mm: float


@dataclass(frozen=True)
class Assessment:
    day: date  # last day of the window
    rain_total_mm: float | None
    normal_mm: float | None  # median of the baseline years
    percentile: float | None
    level: Level


def assess(rain: Mapping[date, float | None], day: date, t: Thresholds) -> Assessment:
    total = window_total(rain, day)
    baseline = [
        year_total
        for year in BASELINE_YEARS
        if (year_total := window_total(rain, same_day_in(year, day))) is not None
    ]
    if total is None or len(baseline) < MIN_BASELINE_YEARS:
        return Assessment(day, total, None, None, Level.UNKNOWN)

    normal = round(statistics.median(baseline), 1)
    as_dry = sum(year_total <= total for year_total in baseline)
    percentile = round(100 * as_dry / len(baseline), 1)
    return Assessment(day, total, normal, percentile, classify(percentile, normal, t))


def classify(percentile: float, normal_mm: float, t: Thresholds) -> Level:
    if normal_mm < t.dry_season_mm:
        return Level.NORMAL
    if percentile <= t.warning_percentile:
        return Level.WARNING
    if percentile <= t.watch_percentile:
        return Level.WATCH
    return Level.NORMAL


def window_total(rain: Mapping[date, float | None], end: date) -> float | None:
    """Rain over the WINDOW_DAYS days ending on `end`. None if any day is missing."""
    return rain_total(rain, window(end))


def window(end: date) -> list[date]:
    return risk.window(end, WINDOW_DAYS)


def same_day_in(year: int, day: date) -> date:
    """`day` moved to `year`. 29 February becomes 28 February in other years."""
    if day.month == 2 and day.day == 29:
        return date(year, 2, 28)
    return day.replace(year=year)


def rule_text(t: Thresholds) -> str:
    return (
        f"Rain of the last {WINDOW_DAYS} days ranked against the same "
        f"{WINDOW_DAYS} days in {BASELINE_YEARS.start}-{BASELINE_YEARS.stop - 1}. "
        f"Warning: as dry as or drier than at most {t.warning_percentile:g}% of "
        f"those years; watch: at most {t.watch_percentile:g}%. Not flagged when a "
        f"normal year gets under {t.dry_season_mm:g} mm (dry season)."
    )
