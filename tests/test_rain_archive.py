import asyncio
from datetime import date, timedelta

import httpx
import pytest
from sqlalchemy import insert

from app.model.models import RainArchive
from app.service.rain_archive import crud
from app.service.rain_archive.service import (
    ArchiveNotLoadedError,
    load,
    top_up,
    year_chunks,
)

DISTRICT = "gasabo"


def fake_archive(requests, mm=1.0, status=200):
    """Answers like Open-Meteo's archive: one value per requested day."""

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        start = date.fromisoformat(request.url.params["start_date"])
        end = date.fromisoformat(request.url.params["end_date"])
        days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
        daily = {
            "time": [d.isoformat() for d in days],
            "precipitation_sum": [mm] * len(days),
        }
        return httpx.Response(status, json={"daily": daily})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def seed(session, start, end, mm=5.0):
    rows = [
        {"district": DISTRICT, "day": start + timedelta(days=i), "precipitation_mm": mm}
        for i in range((end - start).days + 1)
    ]
    session.execute(insert(RainArchive), rows)
    session.commit()


def requested_range(request):
    params = request.url.params
    return date.fromisoformat(params["start_date"]), date.fromisoformat(
        params["end_date"]
    )


def test_year_chunks_split_at_new_year():
    assert year_chunks(date(2024, 11, 1), date(2026, 2, 10)) == [
        (date(2024, 11, 1), date(2024, 12, 31)),
        (date(2025, 1, 1), date(2025, 12, 31)),
        (date(2026, 1, 1), date(2026, 2, 10)),
    ]


def test_load_requests_one_year_at_a_time_and_resumes(session):
    requests = []
    asyncio.run(
        load(session, DISTRICT, date(1993, 6, 30), client=fake_archive(requests))
    )

    assert len(requests) == 3
    assert (
        len(crud.read(session, DISTRICT))
        == (date(1993, 6, 30) - date(1991, 1, 1)).days + 1
    )

    requests.clear()
    asyncio.run(
        load(session, DISTRICT, date(1993, 7, 10), client=fake_archive(requests))
    )

    assert [requested_range(r) for r in requests] == [
        (date(1993, 7, 1), date(1993, 7, 10))
    ]


def test_top_up_needs_a_loaded_archive(session):
    with pytest.raises(ArchiveNotLoadedError):
        asyncio.run(
            top_up(session, DISTRICT, date(2026, 11, 27), client=fake_archive([]))
        )


def test_top_up_refetches_the_last_week_and_replaces_it(session):
    seed(session, date(2026, 11, 1), date(2026, 11, 17))
    requests = []

    last = asyncio.run(
        top_up(session, DISTRICT, date(2026, 11, 27), client=fake_archive(requests))
    )

    assert last == date(2026, 11, 27)
    assert [requested_range(r) for r in requests] == [
        (date(2026, 11, 10), date(2026, 11, 27))
    ]
    rain = crud.read(session, DISTRICT)
    assert len(rain) == 27  # no duplicates
    assert rain[date(2026, 11, 9)] == 5.0  # older days untouched
    assert rain[date(2026, 11, 10)] == 1.0  # revised days replaced


def test_top_up_skips_the_request_when_up_to_date(session):
    seed(session, date(2026, 11, 1), date(2026, 11, 27))
    requests = []

    asyncio.run(
        top_up(session, DISTRICT, date(2026, 11, 27), client=fake_archive(requests))
    )

    assert requests == []


def test_top_up_keeps_stored_data_when_open_meteo_fails(session):
    seed(session, date(2026, 11, 1), date(2026, 11, 17))

    last = asyncio.run(
        top_up(
            session, DISTRICT, date(2026, 11, 27), client=fake_archive([], status=500)
        )
    )

    assert last == date(2026, 11, 17)
    assert len(crud.read(session, DISTRICT)) == 17
