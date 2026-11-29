from datetime import UTC, datetime

from fastapi import APIRouter

from app.api.deps import DbSession, District, HistoryRange
from app.service.flood import service
from app.service.flood.schema import FloodHistory, FloodStatus

FLOOD_ROUTER = APIRouter(prefix="/api/v1/hazards/flood", tags=["flood"])


@FLOOD_ROUTER.get("/{district}", response_model=FloodStatus)
async def get_flood_status(district: District, session: DbSession) -> FloodStatus:
    """Highest river discharge forecast for the next 7 days."""
    return await service.get_status(session, district, datetime.now(UTC))


@FLOOD_ROUTER.get("/{district}/history", response_model=FloodHistory)
async def get_flood_history(
    district: District, dates: HistoryRange, session: DbSession
) -> FloodHistory:
    """One entry per day: that day's river discharge and level. Starts in 1997."""
    return await service.get_history(
        session, district, dates.start, dates.end, datetime.now(UTC)
    )
