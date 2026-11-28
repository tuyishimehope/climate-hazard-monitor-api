"""Public hazard endpoints, computed from the rain archive."""

from datetime import UTC, datetime, timedelta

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


def test_archive_not_loaded_is_503(client):
    response = client.get(f"/api/v1/hazards/drought/{DISTRICT}")

    assert response.status_code == 503
    assert "load_rain_archive" in response.json()["detail"]
