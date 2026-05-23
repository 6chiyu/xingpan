from contextlib import asynccontextmanager

from app.birth_time_rectifier_service import generate_birth_time_rectification
from app.rectifier_dialogue_service import generate_birth_time_rectifier_dialogue
from app.chart_archive_service import save_birth_chart_archive
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.chart_reading_service import generate_chart_reading
from app.chart_service import calculate_birth_chart
from app.env_loader import load_local_env
from app.schemas import (
    BirthChartRequest,
    BirthTimeRectifierDialogueRequest,
    BirthTimeRectifierRequest,
    ChartReadingRequest,
    ResponseEnvelope,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_local_env()
    try:
        from skyfield.api import load

        load.timescale()
        load("de421.bsp")
    except Exception:
        pass
    yield


app = FastAPI(title="AI 印度星盘轻量服务", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/v1/birth-chart", response_model=ResponseEnvelope)
async def birth_chart(payload: BirthChartRequest) -> ResponseEnvelope:
    chart_payload = calculate_birth_chart(payload)
    chart_payload["storage"] = save_birth_chart_archive(payload, chart_payload)
    return ResponseEnvelope(data=chart_payload)


@app.post("/api/v1/chart-reading", response_model=ResponseEnvelope)
async def chart_reading(payload: ChartReadingRequest) -> ResponseEnvelope:
    return ResponseEnvelope(data=await generate_chart_reading(payload))


@app.post("/api/v1/birth-time-rectifier", response_model=ResponseEnvelope)
async def birth_time_rectifier(
    payload: BirthTimeRectifierRequest,
) -> ResponseEnvelope:
    return ResponseEnvelope(data=await generate_birth_time_rectification(payload))


@app.post("/api/v1/birth-time-rectifier/dialogue", response_model=ResponseEnvelope)
async def birth_time_rectifier_dialogue(
    payload: BirthTimeRectifierDialogueRequest,
) -> ResponseEnvelope:
    return ResponseEnvelope(data=await generate_birth_time_rectifier_dialogue(payload))


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
