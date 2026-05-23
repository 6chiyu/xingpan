from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.chart_reading_service import generate_chart_reading
from app.chart_service import calculate_birth_chart
from app.env_loader import load_local_env
from app.schemas import BirthChartRequest, ChartReadingRequest, ResponseEnvelope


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
    return ResponseEnvelope(data=calculate_birth_chart(payload))


@app.post("/api/v1/chart-reading", response_model=ResponseEnvelope)
async def chart_reading(payload: ChartReadingRequest) -> ResponseEnvelope:
    return ResponseEnvelope(data=await generate_chart_reading(payload))


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
