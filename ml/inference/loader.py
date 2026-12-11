"""Production model artifact resolution supporting Render persistent disks and optional remote manifests."""

import json
import logging
from pathlib import Path
import threading
from typing import Dict, Optional

import httpx

from backend.config import PROJECT_ROOT, get_settings

logger = logging.getLogger("digital_trust.ml.loader")
_FETCH_LOCK = threading.Lock()
_MANIFEST_CACHE: Optional[Dict[str, str]] = None


def _get_manifest() -> Dict[str, str]:
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is not None:
        return _MANIFEST_CACHE
    manifest_url = get_settings().MODEL_DOWNLOAD_MANIFEST_URL.strip()
    if not manifest_url:
        _MANIFEST_CACHE = {}
        return _MANIFEST_CACHE
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(manifest_url)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    _MANIFEST_CACHE = {str(k): str(v) for k, v in data.items()}
                    return _MANIFEST_CACHE
    except Exception as exc:
        logger.warning("Unable to load MODEL_DOWNLOAD_MANIFEST_URL: %s", exc)
    _MANIFEST_CACHE = {}
    return _MANIFEST_CACHE


def resolve_model_path(filename: str) -> Optional[Path]:
    """Resolve model file from MODEL_STORAGE_DIR, MODELS_DIR, or optional remote manifest."""
    settings = get_settings()
    candidates = [settings.models_path / filename, PROJECT_ROOT / "backend" / "models" / "artifacts" / filename]
    for path in candidates:
        if path.exists() and path.is_file():
            return path

    manifest = _get_manifest()
    remote_url = manifest.get(filename)
    if not remote_url:
        return None

    with _FETCH_LOCK:
        target = settings.models_path / filename
        if target.exists():
            return target
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with httpx.Client(timeout=60.0, follow_redirects=True) as client:
                resp = client.get(remote_url)
                if resp.status_code == 200 and resp.content:
                    target.write_bytes(resp.content)
                    logger.info("Downloaded model artifact %s (%d bytes) to %s", filename, len(resp.content), target)
                    return target
        except Exception as exc:
            logger.warning("Failed downloading model artifact %s from manifest: %s", filename, exc)
    return None


def artifact_status() -> Dict[str, Dict[str, object]]:
    """Return availability status of all detection model artifacts without exposing internal paths."""
    expected = {
        "fake_news": "fake_news_model.joblib",
        "scam_links": "url_phishing_model.joblib",
        "studentshield": "studentshield_model.joblib",
        "deepfake_audio": "deepfake_audio_model.joblib",
        "deepfake_media": "deepfake_media_model.joblib",
    }
    out: Dict[str, Dict[str, object]] = {}
    for key, fname in expected.items():
        resolved = resolve_model_path(fname)
        out[key] = {
            "artifact_filename": fname,
            "available": resolved is not None,
            "size_bytes": resolved.stat().st_size if resolved else 0,
        }
    return out
