"""Rain archive queries. They don't commit; the service decides when to."""

from datetime import date

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.model.models import RainArchive


def last_day(db: Session, district: str) -> date | None:
    return db.scalar(
        select(func.max(RainArchive.day)).where(RainArchive.district == district)
    )


def read(db: Session, district: str) -> dict[date, float | None]:
    rows = db.execute(
        select(RainArchive.day, RainArchive.precipitation_mm).where(
            RainArchive.district == district
        )
    )
    return {day: mm for day, mm in rows}  # noqa: C416 (dict(rows) treats Result as a mapping)


def replace_range(
    db: Session, district: str, start: date, end: date, days: dict[date, float | None]
) -> None:
    """Replace every stored day in `start`..`end` with `days`."""
    db.execute(
        delete(RainArchive).where(
            RainArchive.district == district, RainArchive.day.between(start, end)
        )
    )
    db.add_all(
        RainArchive(district=district, day=day, precipitation_mm=mm)
        for day, mm in days.items()
    )
