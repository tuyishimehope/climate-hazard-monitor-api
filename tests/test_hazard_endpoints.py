"""Public hazard endpoints: current levels and history."""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import insert, update

from app.model.models import DailyArchive
from app.service.archive.service import DISCHARGE, RAIN, Series, yesterday
from app.service.flood import service as flood

DISTRICT = "gasabo"
YESTERDAY = yesterday(datetime.now(UTC))


def fill(session, series: Series, value: float) -> None:
    """`value` every day from the series' first day until yesterday."""
    days = (YESTERDAY - series.start).days + 1
    rows = [
        {
            "district": DISTRICT,
            "variable": series.name,
            "day": series.start + timedelta(days=i),
            "value": value,
        }
        for i in range(days)
    ]
    session.execute(insert(DailyArchive), rows)
    session.commit()


def set_values(session, series: Series, start, end, value):
    session.execute(
        update(DailyArchive)
        .where(DailyArchive.variable == series.name)
        .where(DailyArchive.day.between(start, end))
        .values(value=value)
    )
    session.commit()


def set_rain(session, start, end, mm):
    set_values(session, RAIN, start, end, mm)


@pytest.fixture
def archive(session):
    """4 mm every day since 1991: a normal 30 days has 120 mm."""
    fill(session, RAIN, 4.0)
    return session


@pytest.fixture
def rivers(session, monkeypatch):
    """10 m3/s a day since 1997, with one peak a year on 1 April.

    The peaks rise from 86 m3/s (1997) to 114 (2025), so the 2-year flow
    (median) is 100 and the 5-year flow (80th percentile) is 109. Forecasts
    come from the returned dict, not the network.
    """
    fill(session, DISCHARGE, 10.0)
    for year in range(1997, 2026):
        peak = 86.0 + year - 1997
        set_values(session, DISCHARGE, date(year, 4, 1), date(year, 4, 1), peak)
    forecast: dict[date, float | None] = {}

    async def fake_fetch(url, variable, lat, lon, start, end, **kwargs):
        assert variable == "river_discharge_median"
        return dict(forecast)

    monkeypatch.setattr(flood.open_meteo, "fetch_daily", fake_fetch)
    monkeypatch.setattr(flood, "_forecasts", {})
    return forecast


def test_dry_month_in_the_wet_pattern_is_a_drought_warning(client, archive):
    set_rain(archive, YESTERDAY - timedelta(days=29), YESTERDAY, 0.5)

    body = client.get(f"/api/v1/hazards/drought/{DISTRICT}").json()

    assert body["level"] == "warning"
    assert body["rain_total_mm"] == 15.0
    assert body["normal_mm"] == 120.0
    assert body["percentile"] == 0.0
    assert body["day"] == body["data_until"] == YESTERDAY.isoformat()
    assert "1991-2020" in body["rule"]


def test_heavy_rain_in_the_last_three_days_is_a_rainfall_warning(client, archive):
    set_rain(archive, YESTERDAY, YESTERDAY, 95.0)

    body = client.get(f"/api/v1/hazards/rainfall/{DISTRICT}").json()

    assert body["level"] == "warning"
    assert body["rain_total_mm"] == 103.0  # 4 + 4 + 95
    assert body["rain_mm"] == 95.0
    assert body["day"] == body["data_until"] == YESTERDAY.isoformat()
    assert body["window_days"] == 3


def test_drought_history_has_one_entry_per_day(client, archive):
    response = client.get(
        f"/api/v1/hazards/drought/{DISTRICT}/history",
        params={"start": "2024-03-01", "end": "2024-03-31"},
    )

    days = response.json()["days"]
    assert response.status_code == 200
    assert len(days) == 31
    assert days[0]["day"] == "2024-03-01"
    assert {d["level"] for d in days} == {"normal"}


def test_history_defaults_to_the_last_90_days(client, archive):
    days = client.get(f"/api/v1/hazards/drought/{DISTRICT}/history").json()["days"]

    assert len(days) == 90
    assert days[-1]["day"] == YESTERDAY.isoformat()


def test_rainfall_history_flags_heavy_rain(client, archive):
    set_rain(archive, date(2024, 4, 10), date(2024, 4, 10), 60.0)

    response = client.get(
        f"/api/v1/hazards/rainfall/{DISTRICT}/history",
        params={"start": "2024-04-09", "end": "2024-04-13"},
    )

    levels = [
        (d["day"], d["rain_total_mm"], d["level"]) for d in response.json()["days"]
    ]
    assert levels == [
        ("2024-04-09", 12.0, "normal"),
        ("2024-04-10", 68.0, "watch"),  # 4 + 4 + 60
        ("2024-04-11", 68.0, "watch"),
        ("2024-04-12", 68.0, "watch"),
        ("2024-04-13", 12.0, "normal"),
    ]


@pytest.mark.parametrize(
    "params",
    [
        {"start": "2024-03-10", "end": "2024-03-01"},  # end before start
        {"start": "2020-01-01", "end": "2024-01-01"},  # more than 366 days
        {"start": "1990-12-01", "end": "1991-01-31"},  # before the archive
        {"end": (YESTERDAY + timedelta(days=1)).isoformat()},  # the future
    ],
)
def test_history_rejects_bad_ranges(client, archive, params):
    response = client.get(f"/api/v1/hazards/drought/{DISTRICT}/history", params=params)

    assert response.status_code == 422


def test_unknown_district_is_404(client):
    assert client.get("/api/v1/hazards/drought/atlantis/history").status_code == 404


@pytest.mark.parametrize(
    ("hazard", "series"),
    [("drought", "rain"), ("rainfall", "rain"), ("flood", "discharge")],
)
def test_archive_not_loaded_is_503(client, hazard, series):
    response = client.get(f"/api/v1/hazards/{hazard}/{DISTRICT}")

    assert response.status_code == 503
    assert (
        f"app.jobs.load_archive --series {series} {DISTRICT}"
        in response.json()["detail"]
    )


def test_flood_status_is_the_forecast_peak(client, rivers):
    today = YESTERDAY + timedelta(days=1)
    rivers.update(
        {today + timedelta(days=i): flow for i, flow in enumerate([60, 90, 105, 80])}
    )

    body = client.get(f"/api/v1/hazards/flood/{DISTRICT}").json()

    assert (body["watch_m3s"], body["warning_m3s"]) == (100.0, 109.0)
    assert body["day"] == (today + timedelta(days=2)).isoformat()
    assert body["discharge_m3s"] == 105.0
    assert body["level"] == "watch"
    assert [d["level"] for d in body["forecast"]] == [
        "normal",
        "normal",
        "watch",
        "normal",
    ]
    assert body["data_until"] == YESTERDAY.isoformat()


def test_flood_status_is_unknown_without_a_forecast(client, rivers):
    body = client.get(f"/api/v1/hazards/flood/{DISTRICT}").json()

    assert body["level"] == "unknown"
    assert body["discharge_m3s"] is None
    assert body["forecast"] == []


def test_flood_history_flags_past_peaks(client, rivers):
    response = client.get(
        f"/api/v1/hazards/flood/{DISTRICT}/history",
        params={"start": "2020-03-31", "end": "2020-04-02"},
    )

    levels = [
        (d["day"], d["discharge_m3s"], d["level"]) for d in response.json()["days"]
    ]
    assert levels == [
        ("2020-03-31", 10.0, "normal"),
        ("2020-04-01", 109.0, "warning"),
        ("2020-04-02", 10.0, "normal"),
    ]


def test_flood_history_before_1997_is_unknown(client, rivers):
    days = client.get(
        f"/api/v1/hazards/flood/{DISTRICT}/history",
        params={"start": "1996-12-31", "end": "1997-01-01"},
    ).json()["days"]

    assert [d["level"] for d in days] == ["unknown", "normal"]
