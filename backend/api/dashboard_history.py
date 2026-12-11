"""Dashboard real-time MySQL statistics, user scan history, and feedback routes."""

from fastapi import APIRouter, Depends, HTTPException

from backend.api.system import api_models_status
from backend.config import get_settings
from backend.database import DatabaseUnavailableError, db
from backend.middleware.auth import get_current_user, get_optional_user
from backend.schemas.common import FeedbackRequest
from backend.utils.security import safe_remove_file

router = APIRouter(prefix="/api", tags=["Dashboard & History"])


@router.get("/dashboard/statistics")
def api_dashboard_statistics():
    """Return genuine database-backed statistics; returns zeros/empty lists when database has no records yet."""
    try:
        total_scans_row = db.fetch_one("SELECT COUNT(*) AS total FROM scans")
        threats_row = db.fetch_one(
            "SELECT COUNT(*) AS total FROM scan_results WHERE risk_level IN ('High Risk', 'Critical Risk')"
        )
        by_module_rows = db.fetch_all(
            "SELECT module_type, COUNT(*) AS count FROM scans GROUP BY module_type"
        )
        risk_dist_rows = db.fetch_all(
            "SELECT risk_level, COUNT(*) AS count FROM scan_results GROUP BY risk_level"
        )
        reports_row = db.fetch_one("SELECT COUNT(*) AS total FROM community_reports")
        users_row = db.fetch_one("SELECT COUNT(*) AS total FROM users")
        recent_scans = db.fetch_all(
            """
            SELECT s.id, s.module_type, s.input_summary, s.input_language, s.created_at,
                   sr.prediction_label, sr.risk_level, sr.calibrated_confidence
            FROM scans s
            LEFT JOIN scan_results sr ON sr.scan_id = s.id
            ORDER BY s.created_at DESC
            LIMIT 10
            """
        )
        recent_activity = db.fetch_all(
            """
            SELECT id, action, resource_type, resource_id, created_at
            FROM audit_logs
            ORDER BY created_at DESC
            LIMIT 10
            """
        )

        module_counts = {row["module_type"]: int(row["count"]) for row in by_module_rows}
        settings = get_settings()
        model_status_payload = api_models_status()
        return {
            "total_scans": int(total_scans_row["total"]) if total_scans_row else 0,
            "potential_threats_detected": int(threats_row["total"]) if threats_row else 0,
            "registered_users_count": int(users_row["total"]) if users_row else 0,
            "news_analysis_count": module_counts.get("fake_news", 0),
            "audio_analysis_count": module_counts.get("deepfake_audio", 0),
            "phishing_urls_count": module_counts.get("scam_link", 0),
            "deepfake_media_count": module_counts.get("deepfake_image", 0) + module_counts.get("deepfake_video", 0),
            "qr_scans_count": module_counts.get("qr_scanner", 0),
            "fact_checks_count": module_counts.get("fact_check", 0),
            "student_scam_count": module_counts.get("student_shield", 0),
            "community_reports_count": int(reports_row["total"]) if reports_row else 0,
            "database_status": {
                "connected": True,
                "database": settings.MYSQL_DATABASE,
                "host": settings.MYSQL_HOST,
                "port": settings.MYSQL_PORT,
            },
            "model_training_summary": model_status_payload.get("models", []),
            "module_breakdown": by_module_rows,
            "risk_distribution": risk_dist_rows,
            "recent_scans": recent_scans,
            "recent_activity": recent_activity,
        }
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/history")
def api_history(current_user: dict = Depends(get_current_user), limit: int = 50):
    try:
        rows = db.fetch_all(
            """
            SELECT s.id, s.module_type, s.input_summary, s.input_language, s.output_language,
                   s.file_path IS NOT NULL AS has_uploaded_file, s.created_at,
                   sr.prediction_label, sr.risk_level, sr.calibrated_confidence, sr.summary_text
            FROM scans s
            LEFT JOIN scan_results sr ON sr.scan_id = s.id
            WHERE s.user_id = %s
            ORDER BY s.created_at DESC
            LIMIT %s
            """,
            (current_user["id"], min(100, max(1, limit))),
        )
        return {"scans": rows}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.delete("/history/{scan_id}")
def api_delete_history_item(scan_id: int, current_user: dict = Depends(get_current_user)):
    try:
        row = db.fetch_one(
            "SELECT id, user_id, file_path FROM scans WHERE id = %s",
            (scan_id,),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Scan record not found.")
        if row["user_id"] != current_user["id"] and current_user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="You can only delete your own scan records.")
        safe_remove_file(row.get("file_path"))
        db.execute("DELETE FROM scans WHERE id = %s", (scan_id,))
        return {"deleted": True, "scan_id": scan_id}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/feedback")
def api_submit_feedback(payload: FeedbackRequest, user: dict = Depends(get_optional_user)):
    try:
        fb_id = db.execute(
            """
            INSERT INTO user_feedback (user_id, scan_id, rating, is_accurate, comments)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user["id"] if user else None,
                payload.scan_id,
                payload.rating,
                None if payload.is_accurate is None else (1 if payload.is_accurate else 0),
                payload.comments,
            ),
        )
        return {"feedback_id": fb_id, "message": "Thank you for your feedback."}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
