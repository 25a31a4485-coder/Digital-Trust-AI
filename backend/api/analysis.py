"""AI detection module routes: Fake News, Audio, Links, Media, QR, Fact-Check, StudentShield, Assistant."""

import json
from pathlib import Path
import re
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from backend.config import get_settings
from backend.database import DatabaseUnavailableError, db
from backend.middleware.auth import client_ip, get_optional_user
from backend.modules.awareness_assistant.service import chat_with_assistant
from backend.modules.deepfake_audio.service import analyze_audio_file
from backend.modules.deepfake_media.service import analyze_image_file, analyze_video_file
from backend.modules.fact_checking.service import verify_claim
from backend.modules.fake_news.service import analyze_news
from backend.modules.qr_scanner.service import analyze_qr_image
from backend.modules.scam_links.service import analyze_url
from backend.modules.studentshield.service import analyze_student_offer
from backend.schemas.common import (
    AssistantChatRequest,
    FactCheckRequest,
    LinkAnalyzeRequest,
    NewsAnalyzeRequest,
    StudentShieldRequest,
    SupportedLang,
)
from backend.services.job_manager import get_job_status, submit_background_job
from backend.services.scan_persistence import create_scan_record, save_scan_result_and_xai, write_audit_log
from backend.utils.security import (
    ALLOWED_AUDIO_EXTS,
    ALLOWED_DOC_EXTS,
    ALLOWED_IMAGE_EXTS,
    ALLOWED_PHOTO_EXTS,
    ALLOWED_VIDEO_EXTS,
    SecurityValidationError,
    build_attachment_url,
    save_validated_upload,
)

router = APIRouter(prefix="/api", tags=["Detection Modules"])


def _persist_news_scan(user_id: Optional[int], text: str, output_lang: str, res: dict, ip: str) -> Optional[int]:
    try:
        scan_id = create_scan_record(
            user_id=user_id,
            module_type="fake_news",
            input_summary=text[:240],
            input_language=res["detected_language"]["language"],
            output_language=output_lang,
        )
        db.execute(
            """
            INSERT INTO news_analysis (
                scan_id, content_text, detected_language, language_confidence,
                classification_label, model_probability, key_indicators_json, extracted_urls_json
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                scan_id,
                text,
                res["detected_language"]["language"],
                res["detected_language"]["confidence"],
                res["classification_label"],
                res["model_probability"],
                json.dumps(res["key_indicators"], ensure_ascii=False),
                json.dumps(res["extracted_urls"], ensure_ascii=False),
            ),
        )
        save_scan_result_and_xai(
            scan_id=scan_id,
            risk=res["risk_assessment"],
            model_version=res["model_version"],
            explanations=res["explanations"],
            evidence_items=res["evidence"],
            extracted_claim=text[:500],
            verification_status=res["fact_check_status"],
        )
        write_audit_log(user_id, "scan_fake_news", "scan", str(scan_id), ip)
        return scan_id
    except DatabaseUnavailableError:
        return None


@router.post("/news/analyze")
def api_analyze_news(
    payload: NewsAnalyzeRequest,
    request: Request,
    user: Optional[dict] = Depends(get_optional_user),
):
    res = analyze_news(
        text=payload.text,
        output_language=payload.output_language,
        override_input_language=payload.override_input_language,
    )
    scan_id = _persist_news_scan(user["id"] if user else None, payload.text, payload.output_language, res, client_ip(request))
    res["scan_id"] = scan_id
    return res


@router.post("/news/analyze-file")
async def api_analyze_news_file(
    request: Request,
    file: UploadFile = File(...),
    output_language: SupportedLang = Form("en"),
    override_input_language: Optional[SupportedLang] = Form(None),
    user: Optional[dict] = Depends(get_optional_user),
):
    try:
        dest, _, _ = await save_validated_upload(file, "documents", ALLOWED_DOC_EXTS, max_size_mb=5)
        text = dest.read_text(encoding="utf-8", errors="replace").strip()
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if len(text) < 10:
        raise HTTPException(status_code=400, detail="Uploaded document does not contain enough text (minimum 10 characters).")

    res = analyze_news(text=text[: get_settings().MAX_TEXT_LENGTH], output_language=output_language, override_input_language=override_input_language)
    scan_id = _persist_news_scan(user["id"] if user else None, text, output_language, res, client_ip(request))
    res["scan_id"] = scan_id
    return res


def _run_and_persist_audio(
    dest: Path,
    filename: str,
    sha256_hex: str,
    output_language: str,
    user_id: Optional[int],
    ip: str,
    progress_cb: Optional[Callable[[str, int], None]] = None,
) -> Dict[str, Any]:
    res = analyze_audio_file(dest, output_language=output_language, progress_cb=progress_cb)
    if progress_cb:
        progress_cb("Saving analysis report", 92)
    scan_id = None
    try:
        scan_id = create_scan_record(
            user_id=user_id,
            module_type="deepfake_audio",
            input_summary=f"Audio upload: {filename}",
            input_language="audio",
            output_language=output_language,
            file_path=str(dest),
            file_hash_sha256=sha256_hex,
        )
        db.execute(
            """
            INSERT INTO audio_analysis (
                scan_id, duration_seconds, sample_rate, silence_ratio,
                spectral_centroid_mean, zcr_mean, mfcc_summary_json,
                waveform_preview_json, classification_label, synthetic_probability
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                scan_id,
                res["duration_seconds"],
                res["sample_rate"],
                res["silence_ratio"],
                res["spectral_centroid_mean"],
                res["zcr_mean"],
                json.dumps(res["mfcc_summary"]),
                json.dumps(res["waveform_preview"]),
                res["classification_label"],
                res["synthetic_probability"],
            ),
        )
        save_scan_result_and_xai(scan_id, res["risk_assessment"], res["model_version"], res["explanations"])
        write_audit_log(user_id, "scan_audio", "scan", str(scan_id), ip)
    except DatabaseUnavailableError:
        pass
    res["scan_id"] = scan_id
    return res


@router.post("/audio/analyze")
async def api_analyze_audio(
    request: Request,
    file: UploadFile = File(...),
    output_language: SupportedLang = Form("en"),
    user: Optional[dict] = Depends(get_optional_user),
):
    settings = get_settings()
    try:
        dest, sha256_hex, _ = await save_validated_upload(file, "audio", ALLOWED_AUDIO_EXTS, max_size_mb=settings.MAX_AUDIO_SIZE_MB)
        return await run_in_threadpool(
            _run_and_persist_audio,
            dest,
            file.filename or dest.name,
            sha256_hex,
            output_language,
            user["id"] if user else None,
            client_ip(request),
        )
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/jobs/audio", status_code=202)
async def api_submit_audio_job(
    request: Request,
    file: UploadFile = File(...),
    output_language: SupportedLang = Form("en"),
    user: Optional[dict] = Depends(get_optional_user),
):
    settings = get_settings()
    try:
        dest, sha256_hex, _ = await save_validated_upload(file, "audio", ALLOWED_AUDIO_EXTS, max_size_mb=settings.MAX_AUDIO_SIZE_MB)
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    uid = user["id"] if user else None
    ip = client_ip(request)
    fname = file.filename or dest.name
    return submit_background_job(
        "deepfake_audio",
        lambda cb: _run_and_persist_audio(dest, fname, sha256_hex, output_language, uid, ip, progress_cb=cb),
    )


@router.post("/links/analyze")
def api_analyze_link(
    payload: LinkAnalyzeRequest,
    request: Request,
    user: Optional[dict] = Depends(get_optional_user),
):
    try:
        res = analyze_url(payload.url, output_language=payload.output_language)
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    scan_id = None
    try:
        scan_id = create_scan_record(
            user_id=user["id"] if user else None,
            module_type="scam_link",
            input_summary=res["normalized_url"][:250],
            input_language="url",
            output_language=payload.output_language,
        )
        db.execute(
            """
            INSERT INTO link_analysis (
                scan_id, submitted_url, normalized_domain, uses_https, is_ip_based,
                url_length, subdomain_count, special_char_count, brand_impersonation_target,
                ssrf_blocked, threat_intel_match, threat_intel_sources_json, features_json, phishing_probability
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                scan_id,
                res["submitted_url"][:2048],
                res["normalized_domain"][:255],
                1 if res["uses_https"] else 0,
                1 if res["is_ip_based"] else 0,
                res["url_length"],
                res["subdomain_count"],
                res["special_char_count"],
                res["brand_impersonation_target"],
                1 if res["ssrf_blocked"] else 0,
                1 if res["threat_intel_match"] else 0,
                json.dumps(res["threat_intel_sources"]),
                json.dumps(res["features"]),
                res["phishing_probability"],
            ),
        )
        save_scan_result_and_xai(scan_id, res["risk_assessment"], res["model_version"], res["explanations"])
        write_audit_log(user["id"] if user else None, "scan_link", "scan", str(scan_id), client_ip(request))
    except DatabaseUnavailableError:
        pass
    res["scan_id"] = scan_id
    return res


def _run_and_persist_media(
    dest: Path,
    filename: str,
    sha256_hex: str,
    is_video: bool,
    output_language: str,
    user_id: Optional[int],
    ip: str,
    progress_cb: Optional[Callable[[str, int], None]] = None,
) -> Dict[str, Any]:
    if is_video:
        res = analyze_video_file(dest, output_language=output_language, progress_cb=progress_cb)
        module_type = "deepfake_video"
    else:
        res = analyze_image_file(dest, output_language=output_language, progress_cb=progress_cb)
        module_type = "deepfake_image"

    if progress_cb:
        progress_cb("Saving analysis report", 94)
    scan_id = None
    try:
        scan_id = create_scan_record(
            user_id=user_id,
            module_type=module_type,
            input_summary=f"{res['media_type'].title()} upload: {filename}",
            input_language="media",
            output_language=output_language,
            file_path=str(dest),
            file_hash_sha256=sha256_hex,
        )
        db.execute(
            """
            INSERT INTO media_analysis (
                scan_id, media_type, width, height, frame_count_analyzed, faces_detected,
                classification_label, manipulation_probability, temporal_consistency_score, forensic_metrics_json
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                scan_id,
                res["media_type"],
                res["width"],
                res["height"],
                res["frame_count_analyzed"],
                res["faces_detected"],
                res["classification_label"],
                res["manipulation_probability"],
                res["temporal_consistency_score"],
                json.dumps(res["forensic_metrics"]),
            ),
        )
        save_scan_result_and_xai(scan_id, res["risk_assessment"], res["model_version"], res["explanations"])
        write_audit_log(user_id, f"scan_{module_type}", "scan", str(scan_id), ip)
    except DatabaseUnavailableError:
        pass
    res["scan_id"] = scan_id
    return res


@router.post("/media/analyze")
async def api_analyze_media(
    request: Request,
    file: UploadFile = File(...),
    media_kind: Optional[str] = Form(None),
    output_language: SupportedLang = Form("en"),
    user: Optional[dict] = Depends(get_optional_user),
):
    settings = get_settings()
    filename = (file.filename or "").lower()
    is_video = media_kind == "video" or any(filename.endswith(ext) for ext in ALLOWED_VIDEO_EXTS)

    try:
        if is_video:
            dest, sha256_hex, _ = await save_validated_upload(file, "videos", ALLOWED_VIDEO_EXTS, max_size_mb=settings.MAX_VIDEO_SIZE_MB)
        else:
            dest, sha256_hex, _ = await save_validated_upload(file, "images", ALLOWED_IMAGE_EXTS, max_size_mb=settings.MAX_IMAGE_SIZE_MB)
        return await run_in_threadpool(
            _run_and_persist_media,
            dest,
            file.filename or dest.name,
            sha256_hex,
            is_video,
            output_language,
            user["id"] if user else None,
            client_ip(request),
        )
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/jobs/media", status_code=202)
async def api_submit_media_job(
    request: Request,
    file: UploadFile = File(...),
    media_kind: Optional[str] = Form(None),
    output_language: SupportedLang = Form("en"),
    user: Optional[dict] = Depends(get_optional_user),
):
    settings = get_settings()
    filename = (file.filename or "").lower()
    is_video = media_kind == "video" or any(filename.endswith(ext) for ext in ALLOWED_VIDEO_EXTS)
    try:
        if is_video:
            dest, sha256_hex, _ = await save_validated_upload(file, "videos", ALLOWED_VIDEO_EXTS, max_size_mb=settings.MAX_VIDEO_SIZE_MB)
        else:
            dest, sha256_hex, _ = await save_validated_upload(file, "images", ALLOWED_IMAGE_EXTS, max_size_mb=settings.MAX_IMAGE_SIZE_MB)
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    uid = user["id"] if user else None
    ip = client_ip(request)
    fname = file.filename or dest.name
    return submit_background_job(
        "deepfake_video" if is_video else "deepfake_image",
        lambda cb: _run_and_persist_media(dest, fname, sha256_hex, is_video, output_language, uid, ip, progress_cb=cb),
    )


@router.get("/jobs/{job_id}")
def api_get_job_status(job_id: str):
    status_obj = get_job_status(job_id)
    if not status_obj:
        raise HTTPException(status_code=404, detail="Job not found or expired.")
    return status_obj


@router.post("/qr/analyze")
async def api_analyze_qr(
    request: Request,
    file: UploadFile = File(...),
    output_language: SupportedLang = Form("en"),
    user: Optional[dict] = Depends(get_optional_user),
):
    settings = get_settings()
    try:
        dest, sha256_hex, _ = await save_validated_upload(file, "qr", ALLOWED_IMAGE_EXTS, max_size_mb=settings.MAX_IMAGE_SIZE_MB)
        res = await run_in_threadpool(analyze_qr_image, dest, output_language)
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    scan_id = None
    try:
        scan_id = create_scan_record(
            user_id=user["id"] if user else None,
            module_type="qr_scanner",
            input_summary=f"QR upload: {file.filename}",
            input_language="qr",
            output_language=output_language,
            file_path=str(dest),
            file_hash_sha256=sha256_hex,
        )
        db.execute(
            """
            INSERT INTO qr_analysis (
                scan_id, decoded_payload, payload_type, extracted_url,
                upi_details_json, suspicious_indicators_json
            ) VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                scan_id,
                res["decoded_payload"],
                res["payload_type"],
                res["extracted_url"],
                json.dumps(res["upi_details"]) if res["upi_details"] else None,
                json.dumps(res["suspicious_indicators"]),
            ),
        )
        save_scan_result_and_xai(scan_id, res["risk_assessment"], "qr-scanner-1.0", res["explanations"])
        write_audit_log(user["id"] if user else None, "scan_qr", "scan", str(scan_id), client_ip(request))
    except DatabaseUnavailableError:
        pass
    res["scan_id"] = scan_id
    return res


@router.post("/factcheck/verify")
def api_factcheck(
    payload: FactCheckRequest,
    request: Request,
    user: Optional[dict] = Depends(get_optional_user),
):
    res = verify_claim(
        claim_text=payload.claim,
        output_language=payload.output_language,
        override_input_language=payload.override_input_language,
    )
    scan_id = None
    try:
        scan_id = create_scan_record(
            user_id=user["id"] if user else None,
            module_type="fact_check",
            input_summary=payload.claim[:240],
            input_language=res["detected_language"]["language"],
            output_language=payload.output_language,
        )
        evidence_all = res["contradicting_evidence"] + res["supporting_evidence"] + res["neutral_evidence"]
        save_scan_result_and_xai(
            scan_id=scan_id,
            risk=res["risk_assessment"],
            model_version="rag-factcheck-1.0",
            explanations=res["explanations"],
            evidence_items=evidence_all,
            extracted_claim=res["extracted_claim"],
            verification_status=res["verification_status"],
        )
        write_audit_log(user["id"] if user else None, "scan_factcheck", "scan", str(scan_id), client_ip(request))
    except DatabaseUnavailableError:
        pass
    res["scan_id"] = scan_id
    return res


_SAFE_ATTACHMENT_SUBDIRS = {"studentshield", "assistant", "evidence", "media", "qr"}
_SAFE_ATTACHMENT_NAME_RE = re.compile(r"^[a-f0-9]{32}\.(jpg|jpeg|png|webp|bmp)$")


@router.get("/attachments/{subdir}/{filename}")
def api_get_attachment(subdir: str, filename: str):
    """Serve persisted user-uploaded image attachments safely without path traversal."""
    if subdir not in _SAFE_ATTACHMENT_SUBDIRS or not _SAFE_ATTACHMENT_NAME_RE.match(filename):
        raise HTTPException(status_code=404, detail="Attachment not found.")
    target = (get_settings().upload_path / subdir / filename).resolve()
    base = (get_settings().upload_path / subdir).resolve()
    if base not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail="Attachment not found.")
    ext = target.suffix.lower()
    media_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
    }
    return FileResponse(
        path=str(target),
        media_type=media_types.get(ext, "application/octet-stream"),
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "public, max-age=86400",
        },
    )


def _persist_studentshield_scan(
    user_id: Optional[int],
    offer_text: str,
    output_language: str,
    res: Dict[str, Any],
    ip: str,
    file_path: Optional[str] = None,
    file_hash_sha256: Optional[str] = None,
) -> Optional[int]:
    try:
        scan_id = create_scan_record(
            user_id=user_id,
            module_type="student_shield",
            input_summary=offer_text[:240],
            input_language=res["detected_language"]["language"],
            output_language=output_language,
            file_path=file_path,
            file_hash_sha256=file_hash_sha256,
        )
        db.execute(
            """
            INSERT INTO student_scam_analysis (
                scan_id, offer_text, category_prediction, claimed_organization,
                payment_request_detected, payment_amount_text, embedded_urls_json,
                official_domain_verified, suspicious_indicators_json, model_confidence
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                scan_id,
                offer_text,
                res["category_prediction"],
                res["claimed_organization"],
                1 if res["payment_request_detected"] else 0,
                res["payment_amount_text"],
                json.dumps(res["embedded_urls"]),
                None if res["official_domain_verified"] is None else (1 if res["official_domain_verified"] else 0),
                json.dumps(res["suspicious_indicators"]),
                res["model_confidence"],
            ),
        )
        save_scan_result_and_xai(
            scan_id=scan_id,
            risk=res["risk_assessment"],
            model_version=res["model_version"],
            explanations=res["explanations"],
            evidence_items=res["evidence"],
            extracted_claim=offer_text[:400],
        )
        write_audit_log(user_id, "scan_studentshield", "scan", str(scan_id), ip)
        return scan_id
    except DatabaseUnavailableError:
        return None


@router.post("/studentshield/analyze")
def api_studentshield(
    payload: StudentShieldRequest,
    request: Request,
    user: Optional[dict] = Depends(get_optional_user),
):
    res = analyze_student_offer(
        text=payload.text,
        output_language=payload.output_language,
        override_input_language=payload.override_input_language,
    )
    scan_id = _persist_studentshield_scan(
        user_id=user["id"] if user else None,
        offer_text=payload.text,
        output_language=payload.output_language,
        res=res,
        ip=client_ip(request),
    )
    res["scan_id"] = scan_id
    return res


@router.post("/studentshield/analyze-with-photo")
async def api_studentshield_with_photo(
    request: Request,
    text: str = Form(""),
    output_language: SupportedLang = Form("en"),
    override_input_language: Optional[SupportedLang] = Form(None),
    photo: Optional[UploadFile] = File(None),
    user: Optional[dict] = Depends(get_optional_user),
):
    cleaned_text = (text or "").strip()
    has_photo = bool(photo and photo.filename)
    if not has_photo and len(cleaned_text) < 10:
        raise HTTPException(
            status_code=422,
            detail="Please enter at least 10 characters of text or attach a photo (JPG, JPEG, PNG, WEBP).",
        )

    attachment: Optional[Dict[str, Any]] = None
    dest: Optional[Path] = None
    sha256_hex: Optional[str] = None
    img_res: Optional[Dict[str, Any]] = None
    qr_res: Optional[Dict[str, Any]] = None

    if has_photo and photo is not None:
        try:
            dest, sha256_hex, size_bytes = await save_validated_upload(
                photo,
                "studentshield",
                ALLOWED_PHOTO_EXTS,
                max_size_mb=get_settings().MAX_IMAGE_SIZE_MB,
                verify_image=True,
            )
            img_res = await run_in_threadpool(analyze_image_file, dest, output_language)
            qr_res = await run_in_threadpool(analyze_qr_image, dest, output_language)
            attachment = {
                "url": build_attachment_url("studentshield", dest.name),
                "filename": Path(photo.filename or dest.name).name[:120],
                "content_type": photo.content_type or "image/jpeg",
                "size_bytes": size_bytes,
                "sha256": sha256_hex,
                "width": img_res["width"],
                "height": img_res["height"],
            }
        except SecurityValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    qr_payload = (qr_res or {}).get("decoded_payload") or ""
    qr_url = (qr_res or {}).get("extracted_url") or ""
    combined_parts = [p for p in [cleaned_text, qr_payload] if p]
    combined_text = "\n".join(combined_parts).strip()

    if len(combined_text) >= 10:
        res = await run_in_threadpool(
            analyze_student_offer,
            combined_text,
            output_language,
            override_input_language,
        )
    else:
        from backend.modules.risk_engine.engine import assess_unified_risk

        indicators = [
            f"Attached photo inspected ({img_res['width']}x{img_res['height']} px, {img_res['faces_detected']} face(s) detected).",
        ]
        if qr_res and qr_res.get("decoded"):
            indicators.append(f"QR payload decoded from photo ({qr_res.get('payload_type')}): {qr_payload[:160]}")
        else:
            indicators.append("No QR payment or URL code detected inside the attached photo.")
        indicators.append(
            "Image-only submission: verify the sender domain (.gov.in, .ac.in, or official company career site) and avoid paying registration fees."
        )

        # Escalate if QR scan detected UPI payment or high/critical link risk
        qr_risk_level = (qr_res or {}).get("risk_assessment").risk_level if qr_res else "Inconclusive"
        if qr_res and qr_res.get("payload_type") == "upi_payment":
            cat_pred = "Academic phishing"
            payment_flag = True
            risk_assessment = qr_res["risk_assessment"]
        elif qr_risk_level in {"High Risk", "Critical Risk"}:
            cat_pred = "Academic phishing"
            payment_flag = False
            risk_assessment = qr_res["risk_assessment"]
        else:
            cat_pred = "Unverified recruitment claim"
            payment_flag = False
            risk_assessment = assess_unified_risk(
                module_type="student_shield",
                prediction_label=cat_pred,
                calibrated_probability=None,
                output_language=output_language,
                key_signals=indicators,
                recommendation_keys=["rec_never_pay", "rec_verify_official", "rec_no_otp", "rec_report_cyber"],
                module_signals={
                    "image_only": True,
                    "width": img_res["width"],
                    "height": img_res["height"],
                    "qr_decoded": bool(qr_res and qr_res.get("decoded")),
                },
                model_trained=False,
            )

        res = {
            "detected_language": {"language": output_language, "method": "image_attachment_submission", "is_supported": True},
            "category_prediction": cat_pred,
            "claimed_organization": None,
            "official_domains_for_org": [],
            "payment_request_detected": payment_flag,
            "payment_amount_text": None,
            "official_fee_context": False,
            "official_domain_verified": None,
            "embedded_urls": [{"url": qr_url, "risk_level": qr_risk_level}] if qr_url else [],
            "suspicious_indicators": indicators,
            "model_confidence": None,
            "evidence": [],
            "model_version": "studentshield-photo-1.0",
            "risk_assessment": risk_assessment,
            "explanations": list((qr_res or {}).get("explanations", [])) + list((img_res or {}).get("explanations", [])),
        }

    # Add photo inspection context when both text and photo were provided
    if attachment and len(combined_text) >= 10:
        res["suspicious_indicators"] = list(res.get("suspicious_indicators", []))
        res["suspicious_indicators"].append(
            f"Attached photo inspected ({img_res['width']}x{img_res['height']} px, {img_res['faces_detected']} face(s) detected)."
        )
        if qr_res and qr_res.get("decoded"):
            res["suspicious_indicators"].append(
                f"QR code inside attached photo decoded ({qr_res.get('payload_type')}): {qr_payload[:160]}"
            )
            if qr_res.get("payload_type") == "upi_payment":
                res["payment_request_detected"] = True
        if img_res and img_res.get("explanations"):
            res["explanations"] = list(res.get("explanations", [])) + list(img_res["explanations"])

    summary_text = cleaned_text or f"[Photo attachment: {attachment['filename'] if attachment else 'image'}]"
    scan_id = _persist_studentshield_scan(
        user_id=user["id"] if user else None,
        offer_text=summary_text,
        output_language=output_language,
        res=res,
        ip=client_ip(request),
        file_path=str(dest) if dest else None,
        file_hash_sha256=sha256_hex,
    )
    res["scan_id"] = scan_id
    res["submitted_text"] = cleaned_text
    res["attachment"] = attachment
    res["image_forensics"] = (
        {
            "width": img_res["width"],
            "height": img_res["height"],
            "faces_detected": img_res["faces_detected"],
            "forensic_metrics": img_res["forensic_metrics"],
        }
        if img_res
        else None
    )
    res["qr_inspection"] = (
        {
            "decoded": qr_res["decoded"],
            "payload_type": qr_res["payload_type"],
            "decoded_payload": qr_res["decoded_payload"],
        }
        if qr_res
        else None
    )
    return res


@router.post("/assistant/chat")
def api_assistant_chat(
    payload: AssistantChatRequest,
    user: Optional[dict] = Depends(get_optional_user),
):
    return chat_with_assistant(
        message=payload.message,
        output_language=payload.output_language,
        session_key=payload.session_key,
        user_id=user["id"] if user else None,
    )


@router.post("/assistant/chat-with-photo")
async def api_assistant_chat_with_photo(
    message: str = Form(""),
    session_key: Optional[str] = Form(None),
    output_language: SupportedLang = Form("en"),
    photo: Optional[UploadFile] = File(None),
    user: Optional[dict] = Depends(get_optional_user),
):
    clean_msg = (message or "").strip()
    has_photo = bool(photo and photo.filename)
    if not clean_msg and not has_photo:
        raise HTTPException(status_code=422, detail="Please enter a message or attach a photo.")

    attachment: Optional[Dict[str, Any]] = None
    photo_note: Optional[str] = None
    if has_photo and photo is not None:
        try:
            dest, sha256_hex, size_bytes = await save_validated_upload(
                photo,
                "assistant",
                ALLOWED_PHOTO_EXTS,
                max_size_mb=get_settings().MAX_IMAGE_SIZE_MB,
                verify_image=True,
            )
            img_res = await run_in_threadpool(analyze_image_file, dest, output_language)
            qr_res = await run_in_threadpool(analyze_qr_image, dest, output_language)
            attachment = {
                "url": build_attachment_url("assistant", dest.name),
                "filename": Path(photo.filename or dest.name).name[:120],
                "content_type": photo.content_type or "image/jpeg",
                "size_bytes": size_bytes,
                "sha256": sha256_hex,
                "width": img_res["width"],
                "height": img_res["height"],
            }
            if qr_res.get("decoded") and qr_res.get("decoded_payload"):
                photo_note = (
                    f"Photo inspection ({img_res['width']}x{img_res['height']} px): "
                    f"QR payload detected ({qr_res.get('payload_type')}): {qr_res['decoded_payload'][:200]}. "
                    f"Risk assessment: {qr_res['risk_assessment'].risk_level}."
                )
            else:
                photo_note = (
                    f"Photo attached and inspected ({img_res['width']}x{img_res['height']} px, "
                    f"{img_res['faces_detected']} face(s) detected, no embedded QR code found). "
                    "Always verify sender email/URLs against official organization portals and never pay registration fees or share OTPs."
                )
        except SecurityValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return await run_in_threadpool(
        chat_with_assistant,
        clean_msg,
        output_language,
        session_key,
        user["id"] if user else None,
        attachment,
        photo_note,
    )


@router.get("/assistant/history/{session_key}")
def api_assistant_history(session_key: str):
    try:
        rows = db.fetch_all(
            "SELECT id, role, language, message_text, sources_json, created_at FROM chat_history WHERE session_key = %s ORDER BY id ASC",
            (session_key,),
        )
        for row in rows:
            raw_sources = row.get("sources_json")
            if isinstance(raw_sources, str):
                try:
                    raw_sources = json.loads(raw_sources)
                except Exception:
                    raw_sources = []
            if isinstance(raw_sources, dict):
                row["attachment"] = raw_sources.get("attachment")
                row["sources"] = raw_sources.get("sources", [])
                row["sources_json"] = row["sources"]
            else:
                row["attachment"] = None
                row["sources"] = raw_sources or []
        return {"session_key": session_key, "messages": rows}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.delete("/assistant/history/{session_key}")
def api_delete_assistant_history(session_key: str):
    try:
        deleted = db.execute("DELETE FROM chat_history WHERE session_key = %s", (session_key,))
        return {"session_key": session_key, "deleted_rows": deleted}
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
