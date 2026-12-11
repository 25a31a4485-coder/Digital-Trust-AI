"""System health, MySQL health, language metadata, and model training/metrics routes."""

import json
from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException

from backend.config import PROJECT_ROOT, get_settings
from backend.database import DatabaseUnavailableError, db
from backend.modules.multilingual.service import SUPPORTED_LANGUAGES
from ml.datasets.registry import inspect_all_datasets
from ml.inference.loader import artifact_status

router = APIRouter(prefix="/api", tags=["System & Configuration"])


def _load_report_json() -> Dict[str, Any]:
    for candidate in [
        PROJECT_ROOT / "ml" / "reports" / "evaluation_report.json",
        PROJECT_ROOT / "training" / "evaluation_report.json",
    ]:
        if candidate.exists():
            return json.loads(candidate.read_text(encoding="utf-8"))
    return {"available": False, "generated_at": None, "models": {}}


def _query_db_model_records() -> List[Dict[str, Any]]:
    try:
        return db.fetch_all(
            """
            SELECT model_name, model_version, training_status, dataset_name, dataset_size,
                   train_samples, test_samples, accuracy, precision_score, recall_score,
                   f1_score, roc_auc, eer, confusion_matrix_json, per_language_json,
                   notes, trained_at
            FROM model_training_records
            ORDER BY id ASC
            """
        )
    except Exception:
        return []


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
    report = _load_report_json()
    if not report.get("available"):
        return {
            "available": False,
            "message": "No model evaluation report generated yet. Run python -m ml.training.pipeline.",
            "models": {},
        }
    return report


@router.get("/models/status")
def api_models_status():
    report = _load_report_json()
    report_models = report.get("models", {})
    artifacts = artifact_status()
    db_rows = {r["model_name"]: r for r in _query_db_model_records()}
    datasets = inspect_all_datasets()["datasets"]

    statuses: List[Dict[str, Any]] = []
    for key in ["fake_news", "scam_links", "studentshield", "deepfake_audio", "deepfake_media"]:
        info = report_models.get(key, {})
        db_row = db_rows.get(key, {})
        art_key = "deepfake_media" if key == "deepfake_media" else key
        art_info = artifacts.get(art_key, {})
        metrics = info.get("metrics") or {}
        train_n = int(db_row.get("train_samples") or info.get("train_samples") or 0)
        test_n = int(db_row.get("test_samples") or info.get("test_samples") or 0)
        statuses.append({
            "model_name": key,
            "model_version": db_row.get("model_version") or metrics.get("model_architecture") or ("untrained-0.0" if not art_info.get("available") else "1.0"),
            "training_status": db_row.get("training_status") or info.get("status") or ("trained" if art_info.get("available") else "awaiting_dataset"),
            "artifact_available": bool(art_info.get("available")),
            "dataset_name": db_row.get("dataset_name") or info.get("dataset_source") or info.get("dataset_requirement") or datasets.get(key, {}).get("name", "Not configured"),
            "dataset_size": int(db_row.get("dataset_size") or (train_n + test_n)),
            "training_date": str(db_row.get("trained_at") or report.get("generated_at") or ""),
            "accuracy": float(db_row["accuracy"]) if db_row.get("accuracy") is not None else metrics.get("accuracy"),
            "f1_score": float(db_row["f1_score"]) if db_row.get("f1_score") is not None else (metrics.get("f1_score") if metrics.get("f1_score") is not None else metrics.get("f1_weighted")),
            "note": db_row.get("notes") or info.get("note") or ("" if art_info.get("available") else "Model not trained or unavailable. Please complete model training."),
        })

    return {
        "generated_at": report.get("generated_at"),
        "mysql_backed": bool(db_rows),
        "models": statuses,
    }


@router.get("/models/metrics")
def api_models_metrics():
    report = _load_report_json()
    db_rows = _query_db_model_records()
    sanitized_models: Dict[str, Any] = {}
    for key, info in (report.get("models") or {}).items():
        clean_entry = {k: v for k, v in info.items() if k != "artifact_path"}
        sanitized_models[key] = clean_entry
    return {
        "available": bool(report.get("available")),
        "generated_at": report.get("generated_at"),
        "mysql_records_count": len(db_rows),
        "models": sanitized_models,
        "database_records": db_rows,
    }
