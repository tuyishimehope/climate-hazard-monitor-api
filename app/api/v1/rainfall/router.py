from datetime import UTC, datetime

from fastapi import APIRouter

from app.api.deps import DbSession, District, HistoryRange
from app.service.rainfall import service
from app.service.rainfall.schema import RainfallHistory, RainfallStatus

RAINFALL_ROUTER = APIRouter(prefix="/api/v1/hazards/rainfall", tags=["rainfall"])


@RAINFALL_ROUTER.get("/{district}", response_model=RainfallStatus)
async def get_rainfall_status(district: District, session: DbSession) -> RainfallStatus:
    """Rain of the 3 days ending yesterday."""
    return await service.get_status(session, district, datetime.now(UTC))


@RAINFALL_ROUTER.get("/{district}/history", response_model=RainfallHistory)
async def get_rainfall_history(
    district: District, dates: HistoryRange, session: DbSession
) -> RainfallHistory:
    """One entry per day; each level covers the 3 days ending on that day."""
    return await service.get_history(
        session, district, dates.start, dates.end, datetime.now(UTC)
    )
