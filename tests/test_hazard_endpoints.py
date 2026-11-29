"""Public endpoints for current drought and the history of both hazards."""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import insert, update

from app.model.models import RainArchive
from app.service.rain_archive.service import ARCHIVE_START, yesterday

DISTRICT = "gasabo"
YESTERDAY = yesterday(datetime.now(UTC))


@pytest.fixture
def archive(session):
    """4 mm every day since 1991: a normal 30 days has 120 mm."""
    days = (YESTERDAY - ARCHIVE_START).days + 1
    rows = [
        {
            "district": DISTRICT,
            "day": ARCHIVE_START + timedelta(days=i),
            "precipitation_mm": 4.0,
        }
        for i in range(days)
    ]
    session.execute(insert(RainArchive), rows)
    session.commit()
    return session


def set_rain(session, start, end, mm):
    session.execute(
        update(RainArchive)
        .where(RainArchive.day.between(start, end))
        .values(precipitation_mm=mm)
    )
    session.commit()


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


@pytest.mark.parametrize("hazard", ["drought", "rainfall"])
def test_archive_not_loaded_is_503(client, hazard):
    response = client.get(f"/api/v1/hazards/{hazard}/{DISTRICT}")

    assert response.status_code == 503
    assert "load_rain_archive" in response.json()["detail"]
