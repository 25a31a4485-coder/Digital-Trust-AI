"""Lightweight background job manager for long-running audio, image, and video analyses."""

from concurrent.futures import ThreadPoolExecutor
import logging
import threading
import time
from typing import Any, Callable, Dict, Optional
import uuid

from fastapi.encoders import jsonable_encoder

logger = logging.getLogger("digital_trust.jobs")

_JOB_LOCK = threading.Lock()
_JOBS: Dict[str, Dict[str, Any]] = {}
_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="dtai-job")
_MAX_JOB_AGE_SEC = 3600.0
_MAX_STORED_JOBS = 200


def _prune_old_jobs_locked(now: float) -> None:
    expired = [jid for jid, job in _JOBS.items() if now - job["created_ts"] > _MAX_JOB_AGE_SEC]
    for jid in expired:
        _JOBS.pop(jid, None)
    if len(_JOBS) > _MAX_STORED_JOBS:
        oldest = sorted(_JOBS.items(), key=lambda kv: kv[1]["created_ts"])[: len(_JOBS) - _MAX_STORED_JOBS]
        for jid, _ in oldest:
            _JOBS.pop(jid, None)


def submit_background_job(
    job_type: str,
    worker_fn: Callable[[Callable[[str, int], None]], Dict[str, Any]],
) -> Dict[str, Any]:
    """Queue a synchronous analysis task on the background executor and return initial job state."""
    job_id = uuid.uuid4().hex
    now = time.monotonic()
    with _JOB_LOCK:
        _prune_old_jobs_locked(now)
        _JOBS[job_id] = {
            "job_id": job_id,
            "job_type": job_type,
            "status": "queued",
            "stage": "Queued for processing",
            "progress": 5,
            "elapsed_ms": 0.0,
            "result": None,
            "error": None,
            "created_ts": now,
        }

    def update_stage(stage: str, progress: int) -> None:
        with _JOB_LOCK:
            job = _JOBS.get(job_id)
            if job and job["status"] in {"queued", "processing"}:
                job["status"] = "processing"
                job["stage"] = stage
                job["progress"] = max(5, min(99, int(progress)))
                job["elapsed_ms"] = round((time.monotonic() - job["created_ts"]) * 1000.0, 1)

    def _run() -> None:
        update_stage("Starting analysis", 10)
        try:
            raw_result = worker_fn(update_stage)
            encoded = jsonable_encoder(raw_result)
            with _JOB_LOCK:
                job = _JOBS.get(job_id)
                if job:
                    job["status"] = "completed"
                    job["stage"] = "Completed"
                    job["progress"] = 100
                    job["elapsed_ms"] = round((time.monotonic() - job["created_ts"]) * 1000.0, 1)
                    job["result"] = encoded
        except ValueError as exc:
            with _JOB_LOCK:
                job = _JOBS.get(job_id)
                if job:
                    job["status"] = "failed"
                    job["stage"] = "Validation failed"
                    job["elapsed_ms"] = round((time.monotonic() - job["created_ts"]) * 1000.0, 1)
                    job["error"] = str(exc)
        except Exception as exc:
            logger.exception("Background job %s (%s) failed", job_id, job_type)
            with _JOB_LOCK:
                job = _JOBS.get(job_id)
                if job:
                    job["status"] = "failed"
                    job["stage"] = "Processing error"
                    job["elapsed_ms"] = round((time.monotonic() - job["created_ts"]) * 1000.0, 1)
                    job["error"] = f"Processing error: {exc}"

    _EXECUTOR.submit(_run)
    return get_job_status(job_id)  # type: ignore[return-value]


def get_job_status(job_id: str) -> Optional[Dict[str, Any]]:
    with _JOB_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return None
        elapsed = (
            job["elapsed_ms"]
            if job["status"] in {"completed", "failed"}
            else round((time.monotonic() - job["created_ts"]) * 1000.0, 1)
        )
        return {
            "job_id": job["job_id"],
            "job_type": job["job_type"],
            "status": job["status"],
            "stage": job["stage"],
            "progress": job["progress"],
            "elapsed_ms": elapsed,
            "result": job["result"],
            "error": job["error"],
        }
