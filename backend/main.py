"""Digital Trust AI — FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
import logging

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


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.models_path.mkdir(parents=True, exist_ok=True)
    db.init_pool()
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
)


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
