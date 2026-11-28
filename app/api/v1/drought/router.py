from datetime import UTC, datetime

from fastapi import APIRouter

from app.api.deps import DbSession, District
from app.service.drought import service
from app.service.drought.schema import DroughtStatus

DROUGHT_ROUTER = APIRouter(prefix="/api/v1/hazards/drought", tags=["drought"])


@DROUGHT_ROUTER.get("/{district}", response_model=DroughtStatus)
async def get_drought_status(district: District, session: DbSession) -> DroughtStatus:
    return await service.get_status(session, district, datetime.now(UTC))
