"""Archive queries. They don't commit; the service decides when to."""

from datetime import date

from sqlalchemy import ColumnElement, and_, delete, func, select
from sqlalchemy.orm import Session

from app.model.models import DailyArchive


def _of(district: str, variable: str) -> ColumnElement[bool]:
    return and_(DailyArchive.district == district, DailyArchive.variable == variable)


def last_day(db: Session, district: str, variable: str) -> date | None:
    return db.scalar(select(func.max(DailyArchive.day)).where(_of(district, variable)))


def read(db: Session, district: str, variable: str) -> dict[date, float | None]:
    rows = db.execute(
        select(DailyArchive.day, DailyArchive.value).where(_of(district, variable))
    )
    return {day: value for day, value in rows}  # noqa: C416 (dict(rows) treats Result as a mapping)


def replace_range(
    db: Session,
    district: str,
    variable: str,
    start: date,
    end: date,
    days: dict[date, float | None],
) -> None:
    """Replace every stored day in `start`..`end` with `days`."""
    db.execute(
        delete(DailyArchive).where(
            _of(district, variable), DailyArchive.day.between(start, end)
        )
    )
    db.add_all(
        DailyArchive(district=district, variable=variable, day=day, value=value)
        for day, value in days.items()
    )
