"""The river flood rule. Pure functions: no database, no network, no clock.

A river floods when it carries far more water than it usually does at its
highest. "Usually" is measured on the river point's own history: the
highest daily discharge of each year 1997-2025 (its annual maxima).

    2-year flow = median of the annual maxima (exceeded every other year)
    5-year flow = 80th percentile (exceeded about one year in five)

Return periods are how river floods are usually graded (GloFAS warns at
2, 5 and 20 years). Twenty-nine years are too few to estimate a 20-year
flow, so the rule stops at 5.
"""

import statistics
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from app.service.rainfall.risk import Level

BASELINE_YEARS = range(1997, 2026)  # GloFAS data starts in 1997
MIN_BASELINE_YEARS = 20  # fewer complete years than this -> unknown
MIN_DAYS_PER_YEAR = 330  # a year with more days missing is not complete


@dataclass(frozen=True)
class Thresholds:
    watch_m3s: float  # 2-year flow
    warning_m3s: float  # 5-year flow


def thresholds(discharge: Mapping[date, float | None]) -> Thresholds | None:
    """The 2- and 5-year flows, or None if the history is too short."""
    by_year: dict[int, list[float]] = defaultdict(list)
    for day, value in discharge.items():
        if day.year in BASELINE_YEARS and value is not None:
            by_year[day.year].append(value)
    maxima = [max(v) for v in by_year.values() if len(v) >= MIN_DAYS_PER_YEAR]
    if len(maxima) < MIN_BASELINE_YEARS:
        return None
    return Thresholds(
        watch_m3s=round(statistics.median(maxima), 1),
        warning_m3s=round(statistics.quantiles(maxima, n=5)[-1], 1),
    )


def classify(discharge_m3s: float | None, t: Thresholds | None) -> Level:
    if discharge_m3s is None or t is None:
        return Level.UNKNOWN
    if discharge_m3s >= t.warning_m3s:
        return Level.WARNING
    if discharge_m3s >= t.watch_m3s:
        return Level.WATCH
    return Level.NORMAL


def rule_text(forecast_days: int) -> str:
    first, last = BASELINE_YEARS.start, BASELINE_YEARS.stop - 1
    return (
        f"Daily river discharge compared with the highest flow of each year "
        f"{first}-{last} at this river point. Warning: at or above the 5-year "
        f"flow (exceeded about one year in five); watch: at or above the 2-year "
        f"flow (exceeded every other year). Current level: the highest of the "
        f"next {forecast_days} days in the forecast (ensemble median)."
    )
