from datetime import date

import pytest

from app.service.drought.rule import (
    BASELINE_YEARS,
    Thresholds,
    assess,
    same_day_in,
    window,
)
from app.service.rainfall.risk import Level

T = Thresholds(watch_percentile=20, warning_percentile=10, dry_season_mm=20)
DAY = date(2026, 4, 15)  # wet season


def wet_baseline(year: int) -> float:
    """mm/day for each baseline year: 30-day totals 90, 93, ... 177 mm."""
    return 3 + (year - BASELINE_YEARS.start) * 0.1


def rain_with(
    current_mm_per_day, baseline_mm_per_day=wet_baseline, years=BASELINE_YEARS
):
    rain = {}
    for year in years:
        for day in window(same_day_in(year, DAY)):
            rain[day] = baseline_mm_per_day(year)
    for day in window(DAY):
        rain[day] = current_mm_per_day
    return rain


def test_much_drier_than_every_past_year_is_a_warning():
    result = assess(rain_with(2.0), DAY, T)

    assert result.rain_total_mm == 60.0
    assert result.normal_mm == 133.5
    assert result.percentile == 0.0
    assert result.level == Level.WARNING


@pytest.mark.parametrize(
    ("mm_per_day", "percentile", "level"),
    [
        (3.2, 10.0, Level.WARNING),  # ties the 3rd driest year: 3/30, inclusive
        (3.5, 20.0, Level.WATCH),  # ties the 6th driest year: 6/30, inclusive
        (3.6, 23.3, Level.NORMAL),
        (4.4, 50.0, Level.NORMAL),
    ],
)
def test_levels_follow_the_percentile(mm_per_day, percentile, level):
    result = assess(rain_with(mm_per_day), DAY, T)

    assert result.percentile == percentile
    assert result.level == level


def test_no_rain_in_the_dry_season_is_not_a_drought():
    result = assess(rain_with(0.0, baseline_mm_per_day=lambda year: 0.3), DAY, T)

    assert result.normal_mm == 9.0
    assert result.percentile == 0.0
    assert result.level == Level.NORMAL


def test_missing_day_in_the_window_is_unknown():
    rain = rain_with(2.0)
    del rain[DAY]

    result = assess(rain, DAY, T)

    assert result.rain_total_mm is None
    assert result.level == Level.UNKNOWN


def test_too_few_baseline_years_is_unknown():
    rain = rain_with(2.0, years=range(1991, 2015))  # 24 years

    assert assess(rain, DAY, T).level == Level.UNKNOWN


def test_29_february_compares_with_28_february():
    assert same_day_in(1991, date(2024, 2, 29)) == date(1991, 2, 28)
    assert same_day_in(1992, date(2024, 3, 1)) == date(1992, 3, 1)
