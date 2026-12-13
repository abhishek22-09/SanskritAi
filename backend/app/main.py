from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.models import HealthResponse
from app.routers import analyze, results, shlokas
from app.services.asr_service import asr_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    asr_service.load_model()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )


app.mount(
    "/static/reference_audio",
    StaticFiles(directory=str(settings.REFERENCE_AUDIO_DIR)),
    name="reference_audio",
)

app.include_router(shlokas.router)
app.include_router(analyze.router)
app.include_router(results.router)


@app.get("/health", response_model=HealthResponse)
def health_check():
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version=settings.VERSION,
        model_id=settings.ASR_MODEL_ID,
        model_loaded=asr_service.is_loaded,
        device=str(asr_service.device),
    )
