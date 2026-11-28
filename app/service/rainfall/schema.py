from datetime import date, datetime

from pydantic import BaseModel, Field

from app.service.rainfall.risk import Level


class RainfallHazard(BaseModel):
    district: str
    level: Level
    rain_total_mm: float | None
    window_start: date
    window_end: date
    rule: str
    data_updated_at: datetime
    data_outdated: bool
    disclaimer: str


class RainfallDay(BaseModel):
    day: date
    rain_mm: float | None
    rain_total_mm: float | None = Field(
        description="Rain of the 3 days ending on `day`"
    )
    level: Level


class RainfallHistory(BaseModel):
    district: str
    rule: str
    disclaimer: str
    data_until: date = Field(description="Last day of stored rain data")
    days: list[RainfallDay]
