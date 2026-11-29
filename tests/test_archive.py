import asyncio
from datetime import date, timedelta

import httpx
import pytest
from sqlalchemy import insert

from app.model.models import DailyArchive
from app.service.archive import crud
from app.service.archive.service import (
    DISCHARGE,
    RAIN,
    ArchiveNotLoadedError,
    Series,
    load,
    top_up,
    year_chunks,
)

DISTRICT = "gasabo"


def fake_archive(requests, value=1.0, status=200):
    """Answers like Open-Meteo: one value per requested day."""

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        start = date.fromisoformat(request.url.params["start_date"])
        end = date.fromisoformat(request.url.params["end_date"])
        days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
        variable = request.url.params["daily"]
        daily = {"time": [d.isoformat() for d in days], variable: [value] * len(days)}
        return httpx.Response(status, json={"daily": daily})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def seed(session, start, end, value=5.0, series: Series = RAIN):
    rows = [
        {
            "district": DISTRICT,
            "variable": series.name,
            "day": start + timedelta(days=i),
            "value": value,
        }
        for i in range((end - start).days + 1)
    ]
    session.execute(insert(DailyArchive), rows)
    session.commit()


def stored(session, series: Series = RAIN):
    return crud.read(session, DISTRICT, series.name)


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
        load(session, RAIN, DISTRICT, date(1993, 6, 30), client=fake_archive(requests))
    )

    assert len(requests) == 3
    assert len(stored(session)) == (date(1993, 6, 30) - date(1991, 1, 1)).days + 1

    requests.clear()
    asyncio.run(
        load(session, RAIN, DISTRICT, date(1993, 7, 10), client=fake_archive(requests))
    )

    assert [requested_range(r) for r in requests] == [
        (date(1993, 7, 1), date(1993, 7, 10))
    ]


def test_top_up_needs_a_loaded_archive(session):
    with pytest.raises(ArchiveNotLoadedError):
        asyncio.run(
            top_up(session, RAIN, DISTRICT, date(2026, 11, 27), client=fake_archive([]))
        )


def test_top_up_refetches_the_last_week_and_replaces_it(session):
    seed(session, date(2026, 11, 1), date(2026, 11, 17))
    requests = []

    last = asyncio.run(
        top_up(
            session, RAIN, DISTRICT, date(2026, 11, 27), client=fake_archive(requests)
        )
    )

    assert last == date(2026, 11, 27)
    assert [requested_range(r) for r in requests] == [
        (date(2026, 11, 10), date(2026, 11, 27))
    ]
    rain = stored(session)
    assert len(rain) == 27  # no duplicates
    assert rain[date(2026, 11, 9)] == 5.0  # older days untouched
    assert rain[date(2026, 11, 10)] == 1.0  # revised days replaced


def test_top_up_skips_the_request_when_up_to_date(session):
    seed(session, date(2026, 11, 1), date(2026, 11, 27))
    requests = []

    asyncio.run(
        top_up(
            session, RAIN, DISTRICT, date(2026, 11, 27), client=fake_archive(requests)
        )
    )

    assert requests == []


def test_top_up_keeps_stored_data_when_open_meteo_fails(session):
    seed(session, date(2026, 11, 1), date(2026, 11, 17))

    last = asyncio.run(
        top_up(
            session,
            RAIN,
            DISTRICT,
            date(2026, 11, 27),
            client=fake_archive([], status=500),
        )
    )

    assert last == date(2026, 11, 17)
    assert len(stored(session)) == 17


def test_discharge_starts_in_1997_from_the_flood_api(session):
    requests = []
    asyncio.run(
        load(
            session,
            DISCHARGE,
            DISTRICT,
            date(1997, 3, 31),
            client=fake_archive(requests),
        )
    )

    assert [requested_range(r) for r in requests] == [
        (date(1997, 1, 1), date(1997, 3, 31))
    ]
    assert requests[0].url.host == "flood-api.open-meteo.com"
    assert requests[0].url.params["daily"] == "river_discharge"
    assert len(stored(session, DISCHARGE)) == 90
    assert stored(session, RAIN) == {}  # series are stored apart


def test_each_series_tops_up_on_its_own(session):
    seed(session, date(2026, 11, 1), date(2026, 11, 27), series=RAIN)

    with pytest.raises(ArchiveNotLoadedError):
        asyncio.run(
            top_up(
                session,
                DISCHARGE,
                DISTRICT,
                date(2026, 11, 27),
                client=fake_archive([]),
            )
        )
