from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException

from app.api.deps import DbSession, District, HistoryRange
from app.service.rainfall import service
from app.service.rainfall.schema import RainfallHazard, RainfallHistory

RAINFALL_ROUTER = APIRouter(prefix="/api/v1/hazards/rainfall", tags=["rainfall"])


@RAINFALL_ROUTER.get("/{district}", response_model=RainfallHazard)
def get_rainfall_hazard(district: District, session: DbSession) -> RainfallHazard:
    hazard = service.get_hazard(session, district, datetime.now(UTC))
    if hazard is None:
        raise HTTPException(
            404, "No rainfall data stored yet. Run: python -m app.jobs.refresh_rainfall"
        )
    return hazard


@RAINFALL_ROUTER.get("/{district}/history", response_model=RainfallHistory)
async def get_rainfall_history(
    district: District, dates: HistoryRange, session: DbSession
) -> RainfallHistory:
    """One entry per day; each level covers the 3 days ending on that day."""
    return await service.get_history(
        session, district, dates.start, dates.end, datetime.now(UTC)
    )
