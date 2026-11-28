from datetime import UTC, datetime

from fastapi import APIRouter

from app.api.deps import DbSession, District, HistoryRange
from app.service.drought import service
from app.service.drought.schema import DroughtHistory, DroughtStatus

DROUGHT_ROUTER = APIRouter(prefix="/api/v1/hazards/drought", tags=["drought"])


@DROUGHT_ROUTER.get("/{district}", response_model=DroughtStatus)
async def get_drought_status(district: District, session: DbSession) -> DroughtStatus:
    return await service.get_status(session, district, datetime.now(UTC))


@DROUGHT_ROUTER.get("/{district}/history", response_model=DroughtHistory)
async def get_drought_history(
    district: District, dates: HistoryRange, session: DbSession
) -> DroughtHistory:
    """One entry per day; each covers the 30 days ending on that day."""
    return await service.get_history(
        session, district, dates.start, dates.end, datetime.now(UTC)
    )
