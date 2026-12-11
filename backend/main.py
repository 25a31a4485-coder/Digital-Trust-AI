"""Digital Trust AI — FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
import logging
import threading
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from backend.api import analysis, auth, community_admin, dashboard_history, system
from backend.config import get_settings
from backend.database import DatabaseUnavailableError, db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("digital_trust.main")


def _background_startup_warmup() -> None:
    """Initialize MySQL pool and pre-warm lightweight models/JIT kernels without blocking port bind."""
    t0 = time.perf_counter()
    try:
        db.init_pool()
    except Exception as exc:
        logger.warning("Background DB pool warmup error: %s", exc)
    try:
        from backend.modules.deepfake_audio.service import warmup_audio_pipeline
        from backend.modules.deepfake_media.service import _get_face_cascade, load_media_model
        from backend.modules.fake_news.service import load_news_model
        from backend.modules.scam_links.service import load_url_model
        from backend.modules.studentshield.service import load_student_model

        load_news_model()
        load_url_model()
        load_student_model()
        load_media_model()
        _get_face_cascade()
        warmup_audio_pipeline()
    except Exception as exc:
        logger.warning("Background model warmup skipped: %s", exc)
    logger.info("Background startup warmup finished in %.1fms", (time.perf_counter() - t0) * 1000.0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.models_path.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_background_startup_warmup, daemon=True, name="dtai-warmup").start()
    yield
    logger.info("Shutting down Digital Trust AI backend.")


settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"])

app = FastAPI(
    title="Digital Trust AI API",
    description="Multilingual AI-Powered Fake News, Deepfake Detection, Cyber Scam Verification and Student Protection Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
    expose_headers=["X-Process-Time-Ms"],
)


@app.middleware("http")
async def request_timing_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.1f}"
    if elapsed_ms > 500.0:
        logger.info("Slow HTTP %s %s -> %s in %.1fms", request.method, request.url.path, response.status_code, elapsed_ms)
    return response


@app.exception_handler(DatabaseUnavailableError)
async def database_unavailable_handler(request: Request, exc: DatabaseUnavailableError):
    return JSONResponse(
        status_code=503,
        content={
            "detail": str(exc),
            "error_type": "database_unavailable",
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred while processing the request."},
    )


app.include_router(system.router)
app.include_router(auth.router)
app.include_router(analysis.router)
app.include_router(community_admin.router)
app.include_router(dashboard_history.router)


@app.get("/", tags=["System & Configuration"])
def root_status():
    """Root application status and API navigation endpoint."""
    cfg = get_settings()
    return {
        "application": cfg.APP_NAME,
        "tagline": "Verify Before You Trust.",
        "status": "online",
        "environment": cfg.APP_ENV,
        "api_prefix": "/api",
        "documentation": "/docs",
        "health": "/api/health",
        "database_health": "/api/database/health",
    }


@app.get("/health", tags=["System & Configuration"])
def root_health():
    """Platform health-check alias delegating to /api/health."""
    return system.api_health()
