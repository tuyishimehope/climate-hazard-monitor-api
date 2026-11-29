from datetime import date

from pydantic import BaseModel, Field

from app.service.rainfall.risk import Level


class RainfallDay(BaseModel):
    day: date = Field(description="Last day of the 3-day window")
    rain_mm: float | None = Field(description="Rain on `day`")
    rain_total_mm: float | None
    level: Level


class RainfallReport(BaseModel):
    district: str
    window_days: int
    rule: str
    disclaimer: str
    data_until: date = Field(description="Last day of stored rain data")


class RainfallStatus(RainfallReport, RainfallDay):
    pass


class RainfallHistory(RainfallReport):
    days: list[RainfallDay]
