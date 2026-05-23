from datetime import date, time
from typing import Any, Literal

from pydantic import BaseModel, Field


class BirthChartRequest(BaseModel):
    name: str = Field(default="访客", max_length=64)
    birth_date: date
    birth_time: time
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone_offset: float = Field(default=8, ge=-12, le=14)


class ResponseEnvelope(BaseModel):
    code: int = 0
    data: dict[str, Any]


class ChartReadingRequest(BaseModel):
    focus: Literal["core", "career", "love"] = "core"
    question: str = Field(default="", max_length=600)
    location_name: str = Field(default="", max_length=160)
    chart: dict[str, Any]
