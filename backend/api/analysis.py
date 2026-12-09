"""AI detection module routes: Fake News, Audio, Links, Media, QR, Fact-Check, StudentShield, Assistant."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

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
from backend.services.scan_persistence import create_scan_record, save_scan_result_and_xai, write_audit_log
from backend.utils.security import (
    ALLOWED_AUDIO_EXTS,
    ALLOWED_DOC_EXTS,
    ALLOWED_IMAGE_EXTS,
    ALLOWED_VIDEO_EXTS,
    SecurityValidationError,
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
        res = analyze_audio_file(dest, output_language=output_language)
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    scan_id = None
    try:
        scan_id = create_scan_record(
            user_id=user["id"] if user else None,
            module_type="deepfake_audio",
            input_summary=f"Audio upload: {file.filename}",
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
        write_audit_log(user["id"] if user else None, "scan_audio", "scan", str(scan_id), client_ip(request))
    except DatabaseUnavailableError:
        pass
    res["scan_id"] = scan_id
    return res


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
            res = analyze_video_file(dest, output_language=output_language)
            module_type = "deepfake_video"
        else:
            dest, sha256_hex, _ = await save_validated_upload(file, "images", ALLOWED_IMAGE_EXTS, max_size_mb=settings.MAX_IMAGE_SIZE_MB)
            res = analyze_image_file(dest, output_language=output_language)
            module_type = "deepfake_image"
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    scan_id = None
    try:
        scan_id = create_scan_record(
            user_id=user["id"] if user else None,
            module_type=module_type,
            input_summary=f"{res['media_type'].title()} upload: {file.filename}",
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
        write_audit_log(user["id"] if user else None, f"scan_{module_type}", "scan", str(scan_id), client_ip(request))
    except DatabaseUnavailableError:
        pass
    res["scan_id"] = scan_id
    return res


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
        res = analyze_qr_image(dest, output_language=output_language)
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
    scan_id = None
    try:
        scan_id = create_scan_record(
            user_id=user["id"] if user else None,
            module_type="student_shield",
            input_summary=payload.text[:240],
            input_language=res["detected_language"]["language"],
            output_language=payload.output_language,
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
                payload.text,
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
            extracted_claim=payload.text[:400],
        )
        write_audit_log(user["id"] if user else None, "scan_studentshield", "scan", str(scan_id), client_ip(request))
    except DatabaseUnavailableError:
        pass
    res["scan_id"] = scan_id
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


@router.get("/assistant/history/{session_key}")
def api_assistant_history(session_key: str):
    try:
        rows = db.fetch_all(
            "SELECT id, role, language, message_text, sources_json, created_at FROM chat_history WHERE session_key = %s ORDER BY id ASC",
            (session_key,),
        )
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
