from datetime import date

from pydantic import BaseModel, Field

from app.service.rainfall.risk import Level


class DroughtDay(BaseModel):
    day: date = Field(description="Last day of the 30-day window")
    rain_total_mm: float | None
    normal_mm: float | None = Field(
        description="Median rain of the same window in 1991-2020"
    )
    percentile: float | None = Field(
        description="Share (%) of 1991-2020 years that were as dry or drier"
    )
    level: Level


class DroughtReport(BaseModel):
    district: str
    window_days: int
    rule: str
    disclaimer: str
    data_until: date = Field(description="Last day of stored rain data")


class DroughtStatus(DroughtReport, DroughtDay):
    pass


class DroughtHistory(DroughtReport):
    days: list[DroughtDay]
