from datetime import date

from pydantic import BaseModel, Field

from app.service.rainfall.risk import Level


class FloodDay(BaseModel):
    day: date
    discharge_m3s: float | None = Field(description="Daily mean river discharge")
    level: Level


class FloodReport(BaseModel):
    district: str
    river_lat: float = Field(description="GloFAS cell used for this district")
    river_lon: float
    watch_m3s: float | None = Field(description="2-year flow, from 1997-2025")
    warning_m3s: float | None = Field(description="5-year flow, from 1997-2025")
    rule: str
    disclaimer: str
    data_until: date = Field(description="Last day of stored discharge data")


class FloodStatus(FloodReport, FloodDay):
    """`day`, `discharge_m3s` and `level` are the forecast peak."""

    forecast: list[FloodDay] = Field(description="Ensemble median, from today")


class FloodHistory(FloodReport):
    days: list[FloodDay]
