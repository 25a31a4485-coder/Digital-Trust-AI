"""Community scam reporting and role-gated Admin moderation routes."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool

from backend.config import get_settings
from backend.database import DatabaseUnavailableError, db
from backend.middleware.auth import client_ip, get_current_user, require_admin
from backend.modules.community_reports.service import list_public_reports, submit_community_report
from backend.schemas.common import AdminReportUpdateRequest, CommunityReportRequest, SupportedLang
from backend.services.scan_persistence import write_audit_log
from backend.utils.security import ALLOWED_PHOTO_EXTS, SecurityValidationError, save_validated_upload

router = APIRouter(prefix="/api", tags=["Community & Admin"])


@router.post("/community/submit", status_code=201)
def api_submit_report(
    payload: CommunityReportRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    try:
        report_id = submit_community_report(
            user_id=current_user["id"],
            category=payload.category,
            title=payload.title,
            description=payload.description,
            suspected_url_or_entity=payload.suspected_url_or_entity,
            report_language=payload.report_language,
        )
        write_audit_log(current_user["id"], "community_report_submitted", "community_report", str(report_id), client_ip(request))
        return {"report_id": report_id, "status": "Pending review", "message": "Report submitted for analyst review."}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/community/submit-with-evidence", status_code=201)
async def api_submit_report_multipart(
    request: Request,
    category: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    suspected_url_or_entity: Optional[str] = Form(None),
    report_language: SupportedLang = Form("en"),
    evidence_file: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user),
):
    evidence_path = None
    if evidence_file and evidence_file.filename:
        try:
            dest, _, _ = await save_validated_upload(
                evidence_file,
                "evidence",
                ALLOWED_PHOTO_EXTS,
                max_size_mb=get_settings().MAX_IMAGE_SIZE_MB,
                verify_image=True,
            )
            evidence_path = str(dest)
        except SecurityValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        report_id = submit_community_report(
            user_id=current_user["id"],
            category=category,
            title=title,
            description=description,
            suspected_url_or_entity=suspected_url_or_entity,
            report_language=report_language,
            evidence_file_path=evidence_path,
        )
        write_audit_log(current_user["id"], "community_report_submitted", "community_report", str(report_id), client_ip(request))
        return {"report_id": report_id, "status": "Pending review"}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/community/reports")
def api_list_reports(status: Optional[str] = None, limit: int = 50):
    try:
        return list_public_reports(status_filter=status, limit=min(100, max(1, limit)))
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/community/my-reports")
def api_my_reports(current_user: dict = Depends(get_current_user)):
    try:
        rows = db.fetch_all(
            """
            SELECT id, category, title, description, suspected_url_or_entity,
                   report_language, status, reviewer_notes, created_at, updated_at
            FROM community_reports
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (current_user["id"],),
        )
        return {"reports": rows}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/admin/overview")
def api_admin_overview(admin_user: dict = Depends(require_admin)):
    try:
        reports = db.fetch_all(
            """
            SELECT cr.id, cr.category, cr.title, cr.description, cr.suspected_url_or_entity,
                   cr.status, cr.reviewer_notes, cr.created_at, u.email AS reporter_email
            FROM community_reports cr
            LEFT JOIN users u ON u.id = cr.user_id
            ORDER BY cr.created_at DESC
            LIMIT 100
            """
        )
        audits = db.fetch_all(
            "SELECT id, user_id, action, resource_type, resource_id, ip_address, created_at FROM audit_logs ORDER BY created_at DESC LIMIT 50"
        )
        users_count = db.fetch_one("SELECT COUNT(*) AS total FROM users")
        threats_count = db.fetch_one("SELECT COUNT(*) AS total FROM threat_database WHERE is_active = 1")
        return {
            "reports": reports,
            "audit_logs": audits,
            "total_users": users_count["total"] if users_count else 0,
            "active_threats": threats_count["total"] if threats_count else 0,
        }
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.patch("/admin/reports/{report_id}")
def api_admin_update_report(
    report_id: int,
    payload: AdminReportUpdateRequest,
    request: Request,
    admin_user: dict = Depends(require_admin),
):
    try:
        existing = db.fetch_one("SELECT id FROM community_reports WHERE id = %s", (report_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Report not found.")
        db.execute(
            """
            UPDATE community_reports
            SET status = %s, reviewer_notes = %s, reviewed_by = %s, reviewed_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (payload.status, payload.reviewer_notes, admin_user["id"], report_id),
        )
        write_audit_log(
            admin_user["id"],
            "admin_report_status_updated",
            "community_report",
            str(report_id),
            client_ip(request),
            {"new_status": payload.status},
        )
        return {"report_id": report_id, "status": payload.status}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/admin/models/retrain")
async def api_admin_retrain_models(
    request: Request,
    target: str = Query(
        default="all",
        pattern="^(all|fake_news|scam_links|studentshield|deepfake_audio|deepfake_media)$",
    ),
    admin_user: dict = Depends(require_admin),
):
    """Administrator-only endpoint to run dataset-backed model training and sync MySQL metrics."""
    from backend.modules.deepfake_audio.service import load_audio_model
    from backend.modules.deepfake_media.service import load_media_model
    from backend.modules.fake_news.service import load_news_model
    from backend.modules.scam_links.service import load_url_model
    from backend.modules.studentshield.service import load_student_model
    from ml.training.pipeline import run_training_pipeline

    try:
        summary = await run_in_threadpool(run_training_pipeline, target, True)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Refresh in-memory model caches immediately
    load_news_model(force_reload=True)
    load_url_model(force_reload=True)
    load_student_model(force_reload=True)
    load_audio_model(force_reload=True)
    load_media_model(force_reload=True)

    write_audit_log(
        admin_user["id"],
        "admin_models_retrained",
        "model_training",
        target,
        client_ip(request),
        {"target": target, "mysql_synced": summary.get("mysql_synced")},
    )
    sanitized = {k: {ik: iv for ik, iv in v.items() if ik != "artifact_path"} for k, v in summary.get("models", {}).items()}
    return {
        "retrained_target": target,
        "generated_at": summary.get("generated_at"),
        "mysql_synced": summary.get("mysql_synced"),
        "hardware": summary.get("hardware"),
        "models": sanitized,
    }
