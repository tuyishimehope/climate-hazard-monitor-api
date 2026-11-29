from datetime import date, timedelta

import pytest

from app.service.flood.rule import BASELINE_YEARS, Thresholds, classify, thresholds
from app.service.rainfall.risk import Level

T = Thresholds(watch_m3s=100.0, warning_m3s=150.0)


def history(peak_of_year, years=BASELINE_YEARS, base=10.0):
    """`base` every day of `years`, with the year's peak on 1 May."""
    discharge: dict[date, float | None] = {}
    for year in years:
        start = date(year, 1, 1)
        for i in range((date(year, 12, 31) - start).days + 1):
            discharge[start + timedelta(days=i)] = base
        discharge[date(year, 5, 1)] = peak_of_year(year)
    return discharge


def test_thresholds_are_the_2_and_5_year_flows_of_annual_maxima():
    t = thresholds(history(lambda year: 100.0 + year - BASELINE_YEARS.start))

    assert t == Thresholds(watch_m3s=114.0, warning_m3s=123.0)


def test_one_extreme_year_does_not_move_the_thresholds_much():
    t = thresholds(history(lambda year: 5000.0 if year == 2020 else 100.0))

    assert t == Thresholds(watch_m3s=100.0, warning_m3s=100.0)


def test_years_outside_the_baseline_are_ignored():
    discharge = history(lambda year: 100.0)
    discharge |= history(lambda year: 9999.0, years=range(2026, 2027))

    assert thresholds(discharge) == Thresholds(watch_m3s=100.0, warning_m3s=100.0)


def test_incomplete_years_do_not_count():
    discharge = history(lambda year: 100.0)
    for day in list(discharge):
        if day.year >= 2007 and day.month >= 3:  # 19 complete years remain
            discharge[day] = None

    assert thresholds(discharge) is None


def test_no_history_means_no_thresholds():
    assert thresholds({}) is None


@pytest.mark.parametrize(
    ("discharge", "level"),
    [
        (99.9, Level.NORMAL),
        (100.0, Level.WATCH),  # "at or above"
        (149.9, Level.WATCH),
        (150.0, Level.WARNING),
        (None, Level.UNKNOWN),
    ],
)
def test_classify(discharge, level):
    assert classify(discharge, T) == level


def test_classify_without_thresholds_is_unknown():
    assert classify(500.0, None) == Level.UNKNOWN
