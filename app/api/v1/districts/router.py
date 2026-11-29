from fastapi import APIRouter
from pydantic import BaseModel

from app.service.rainfall.districts import PROVINCES

DISTRICTS_ROUTER = APIRouter(prefix="/api/v1/districts", tags=["districts"])


class Province(BaseModel):
    name: str
    districts: list[str]


@DISTRICTS_ROUTER.get("", response_model=list[Province])
def list_districts() -> list[Province]:
    """Rwanda's 30 districts, grouped by province."""
    return [Province(name=name, districts=d) for name, d in PROVINCES.items()]
