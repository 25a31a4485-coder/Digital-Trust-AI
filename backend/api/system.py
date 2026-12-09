"""System health, MySQL health, language metadata, and evaluation report routes."""

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend.config import PROJECT_ROOT, get_settings
from backend.database import db
from backend.modules.multilingual.service import SUPPORTED_LANGUAGES

router = APIRouter(prefix="/api", tags=["System & Configuration"])


@router.get("/health")
def api_health():
    settings = get_settings()
    return {
        "status": "ok",
        "application": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "external_services": settings.external_services_status(),
        "upload_limits_mb": {
            "audio": settings.MAX_AUDIO_SIZE_MB,
            "image": settings.MAX_IMAGE_SIZE_MB,
            "video": settings.MAX_VIDEO_SIZE_MB,
        },
        "data_retention_days": settings.DATA_RETENTION_DAYS,
    }


@router.get("/database/health")
def api_database_health():
    health = db.check_health()
    if not health.get("connected"):
        raise HTTPException(status_code=503, detail=health)
    return health


@router.get("/languages")
def api_languages():
    return {
        "supported_languages": list(SUPPORTED_LANGUAGES.values()),
        "default": "en",
    }


@router.get("/models/evaluations")
def api_model_evaluations():
    report_path = PROJECT_ROOT / "training" / "evaluation_report.json"
    if not report_path.exists():
        return {
            "available": False,
            "message": "No model evaluation report generated yet. Run training/evaluate/evaluate_all.py.",
            "models": {},
        }
    return json.loads(report_path.read_text(encoding="utf-8"))
