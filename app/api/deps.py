"""Dependencies shared by the hazard routers."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.service.rain_archive.service import ARCHIVE_START, yesterday
from app.service.rainfall.districts import DISTRICTS

DEFAULT_HISTORY_DAYS = 90
MAX_HISTORY_DAYS = 366

DbSession = Annotated[Session, Depends(get_session)]


def known_district(district: Annotated[str, Path()]) -> str:
    district = district.lower()
    if district not in DISTRICTS:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Unknown district. Known: {sorted(DISTRICTS)}"
        )
    return district


District = Annotated[str, Depends(known_district)]


@dataclass(frozen=True)
class DateRange:
    start: date
    end: date


def history_range(
    start: Annotated[
        date | None, Query(description="Default: 90 days before end")
    ] = None,
    end: Annotated[date | None, Query(description="Default: yesterday")] = None,
) -> DateRange:
    latest = yesterday(datetime.now(UTC))
    end = end or latest
    start = start or end - timedelta(days=DEFAULT_HISTORY_DAYS - 1)
    if not ARCHIVE_START <= start <= end <= latest:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Dates must satisfy {ARCHIVE_START} <= start <= end <= {latest}",
        )
    if (end - start).days + 1 > MAX_HISTORY_DAYS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"At most {MAX_HISTORY_DAYS} days per request",
        )
    return DateRange(start, end)


HistoryRange = Annotated[DateRange, Depends(history_range)]
