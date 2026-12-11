"""Pytest suite covering all 11 modules, 6 languages, security guards, edge cases, and error handling."""

import io
import json
from pathlib import Path
import sys
import wave

import cv2
from fastapi.testclient import TestClient
import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import DatabaseUnavailableError, db
from backend.main import app
from backend.modules.multilingual.service import detect_language
from backend.utils.security import SecurityValidationError, validate_external_url

client = TestClient(app)


# --- 1. Six-language detection tests ---
@pytest.mark.parametrize(
    "sample_text,expected_lang",
    [
        ("Reserve Bank of India warns citizens never to share OTP or banking PIN via links.", "en"),
        ("బ్యాంకులు ఎప్పుడూ ఫోన్ ద్వారా OTP లేదా PIN అడగవు అని RBI స్పష్టం చేసింది.", "te"),
        ("आरबीआई ने स्पष्ट किया है कि बैंक कभी भी ओटीपी या पिन नहीं मांगते हैं।", "hi"),
        ("வங்கிகள் ஒருபோதும் OTP அல்லது PIN எண்களை SMS மூலம் கேட்காது.", "ta"),
        ("ಬ್ಯಾಂಕ್‌ಗಳು ಎಂದಿಗೂ SMS ಲಿಂಕ್ ಮೂಲಕ OTP ಅಥವಾ PIN ಕೇಳುವುದಿಲ್ಲ.", "kn"),
        ("ബാങ്കുകൾ ഒരിക്കലും SMS ലിങ്കിലൂടെ OTP-യോ PIN-യോ ആവശ്യപ്പെടില്ല.", "ml"),
    ],
)
def test_six_language_detection(sample_text: str, expected_lang: str):
    res = detect_language(sample_text)
    assert res["language"] == expected_lang
    assert res["is_supported"] is True


# --- 2. Health, languages, evaluations ---
def test_health_and_languages():
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "external_services" in data

    langs = client.get("/api/languages")
    assert langs.status_code == 200
    codes = {item["code"] for item in langs.json()["supported_languages"]}
    assert codes == {"en", "te", "hi", "ta", "kn", "ml"}


# --- 3. Fake news: 6 languages + empty input + invalid file ---
@pytest.mark.parametrize(
    "lang,text",
    [
        ("en", "Breaking: Click this unverified link and enter your bank OTP to receive free laptop today!"),
        ("te", "ఉచిత ప్రభుత్వ ల్యాప్‌టాప్ కోసం ఈ WhatsApp లింక్‌పై క్లిక్ చేసి మీ బ్యాంక్ OTP ఇవ్వండి!"),
        ("hi", "मुफ्त सरकारी लैपटॉप पाने के लिए तुरंत इस व्हाट्सएप लिंक पर बैंक विवरण और ओटीपी भरें!"),
        ("ta", "இலவச அரசு மடிக்கணினி பெற இந்த வாட்ஸ்அப் இணைப்பில் உங்கள் வங்கி OTP-ஐ உள்ளிடவும்!"),
        ("kn", "ಉಚಿತ ಸರ್ಕಾರಿ ಲ್ಯಾಪ್‌ಟಾಪ್ ಪಡೆಯಲು ಈ ವಾಟ್ಸಾಪ್ ಲಿಂಕ್ ಕ್ലിಕ್ ಮಾಡಿ ಬ್ಯಾಂಕ್ OTP ನಮೂದಿಸಿ!"),
        ("ml", "സൗജന്യ സർക്കാർ ലാപ്ടോപ്പ് ലഭിക്കാൻ ഈ വാട്സ്ആപ്പ് ലിങ്കിൽ ക്ലിക്ക് ചെയ്ത് OTP നൽകുക!"),
    ],
)
def test_fake_news_multilingual(lang: str, text: str):
    r = client.post("/api/news/analyze", json={"text": text, "output_language": lang})
    assert r.status_code == 200
    body = r.json()
    assert body["detected_language"]["language"] == lang
    assert "risk_assessment" in body
    assert body["risk_assessment"]["risk_level"] in {
        "Low Risk", "Medium Risk", "High Risk", "Critical Risk", "Inconclusive"
    }
    assert len(body["explanations"]) >= 1


def test_fake_news_empty_and_invalid_file():
    r_empty = client.post("/api/news/analyze", json={"text": "   ", "output_language": "en"})
    assert r_empty.status_code == 422

    r_bad_file = client.post(
        "/api/news/analyze-file",
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
        data={"output_language": "en"},
    )
    assert r_bad_file.status_code == 400


# --- 4. Scam link: malformed URL, SSRF protection, brand impersonation ---
def test_scam_links_ssrf_and_malformed():
    with pytest.raises(SecurityValidationError):
        validate_external_url("")
    with pytest.raises(SecurityValidationError):
        validate_external_url("javascript:alert(1)")

    r_bad = client.post("/api/links/analyze", json={"url": "ftp://example.com/file", "output_language": "en"})
    assert r_bad.status_code == 400

    r_ssrf = client.post("/api/links/analyze", json={"url": "http://127.0.0.1:8000/admin", "output_language": "en"})
    assert r_ssrf.status_code == 200
    assert r_ssrf.json()["ssrf_blocked"] is True
    assert r_ssrf.json()["risk_assessment"]["risk_level"] == "Critical Risk"

    r_brand = client.post("/api/links/analyze", json={"url": "http://google-internship-pay.xyz/login", "output_language": "en"})
    assert r_brand.status_code == 200
    assert r_brand.json()["brand_impersonation_target"] == "Google"


# --- 5. Deepfake audio: valid WAV + corrupted audio + invalid format ---
def test_audio_valid_and_corrupted():
    # Generate valid 0.5s 16kHz sine wave WAV in memory
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        t = np.linspace(0, 0.5, 8000, endpoint=False)
        samples = (0.4 * np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)
        wf.writeframes(samples.tobytes())
    buf.seek(0)

    r_ok = client.post(
        "/api/audio/analyze",
        files={"file": ("tone.wav", buf.getvalue(), "audio/wav")},
        data={"output_language": "en"},
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["sample_rate"] == 16000
    assert len(body["waveform_preview"]) > 10
    assert body["classification_label"] in {"Likely bona fide", "Potentially synthetic or manipulated", "Inconclusive"}

    r_corrupt = client.post(
        "/api/audio/analyze",
        files={"file": ("broken.wav", b"not-a-real-wav-file-bytes", "audio/wav")},
        data={"output_language": "en"},
    )
    assert r_corrupt.status_code == 422

    r_bad_ext = client.post(
        "/api/audio/analyze",
        files={"file": ("script.py", b"print(1)", "text/plain")},
        data={"output_language": "en"},
    )
    assert r_bad_ext.status_code == 400


# --- 6. Deepfake image & video: valid image, invalid video, oversized/bad format ---
def test_media_image_and_invalid_video():
    img = np.zeros((160, 160, 3), dtype=np.uint8)
    img[40:120, 40:120] = (180, 120, 90)
    ok, encoded = cv2.imencode(".png", img)
    assert ok

    r_img = client.post(
        "/api/media/analyze",
        files={"file": ("sample.png", encoded.tobytes(), "image/png")},
        data={"media_kind": "image", "output_language": "en"},
    )
    assert r_img.status_code == 200
    assert r_img.json()["media_type"] == "image"
    assert r_img.json()["width"] == 160

    r_bad_vid = client.post(
        "/api/media/analyze",
        files={"file": ("broken.mp4", b"invalid-video-stream", "video/mp4")},
        data={"media_kind": "video", "output_language": "en"},
    )
    assert r_bad_vid.status_code == 422


# --- 7. QR scanner: decode failure handling ---
def test_qr_decode_failure():
    blank = np.full((120, 120, 3), 255, dtype=np.uint8)
    ok, encoded = cv2.imencode(".png", blank)
    assert ok
    r = client.post(
        "/api/qr/analyze",
        files={"file": ("blank.png", encoded.tobytes(), "image/png")},
        data={"output_language": "en"},
    )
    assert r.status_code == 200
    assert r.json()["decoded"] is False
    assert r.json()["payload_type"] == "decode_failed"


# --- 8. Fact-Checking, StudentShield, Assistant ---
def test_factcheck_studentshield_and_assistant():
    r_fc = client.post(
        "/api/factcheck/verify",
        json={"claim": "Google internship requires paying Rs 500 registration fee to confirm seat", "output_language": "en"},
    )
    assert r_fc.status_code == 200
    assert r_fc.json()["verification_status"] == "Contradicted"

    r_fc_true = client.post(
        "/api/factcheck/verify",
        json={"claim": "RBI clarifies banks never ask for OTP or PIN via SMS links.", "output_language": "en"},
    )
    assert r_fc_true.status_code == 200
    assert r_fc_true.json()["verification_status"] == "Supported"
    assert r_fc_true.json()["risk_assessment"]["risk_level"] == "Low Risk"

    r_ss_fake = client.post(
        "/api/studentshield/analyze",
        json={
            "text": "Congratulations! You have been selected for a Google Internship. Pay ₹500 registration fees to confirm your seat at http://google-intern-confirm.xyz",
            "output_language": "en",
        },
    )
    assert r_ss_fake.status_code == 200
    ss_body = r_ss_fake.json()
    assert ss_body["claimed_organization"] == "Google"
    assert ss_body["payment_request_detected"] is True
    assert ss_body["official_domain_verified"] is False
    assert ss_body["risk_assessment"]["risk_level"] in {"High Risk", "Critical Risk"}

    # Contextual check: official exam portal fee must not blindly be tagged Critical Risk solely for mentioning fee
    r_ss_official = client.post(
        "/api/studentshield/analyze",
        json={
            "text": "NPTEL Examination Registration is open on https://swayam.gov.in/. Candidates pay the official exam fee on the SWAYAM portal.",
            "output_language": "en",
        },
    )
    assert r_ss_official.status_code == 200
    assert r_ss_official.json()["official_fee_context"] is True

    r_chat = client.post(
        "/api/assistant/chat",
        json={"message": "How can I identify a fake internship?", "output_language": "te"},
    )
    assert r_chat.status_code == 200
    assert "1930" in r_chat.json()["reply"]


# --- 9. Auth failures, unauthorized admin access, and DB disconnection ---
def test_auth_and_database_disconnection_handling(monkeypatch):
    # Unauthenticated access to protected endpoints must fail with 401
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/admin/overview").status_code == 401

    # Simulate MySQL disconnection -> must return 503 with clear MySQL setup message (never SQLite fallback!)
    def raise_db_down(*args, **kwargs):
        raise DatabaseUnavailableError("MySQL database is unavailable (simulated disconnect).")

    monkeypatch.setattr(db, "fetch_one", raise_db_down)
    monkeypatch.setattr(db, "fetch_all", raise_db_down)
    monkeypatch.setattr(db, "get_connection", raise_db_down)

    r_stats = client.get("/api/dashboard/statistics")
    assert r_stats.status_code == 503
    assert "MySQL" in r_stats.json()["detail"]

    r_login = client.post("/api/auth/login", json={"email": "user@example.com", "password": "Password123!"})
    assert r_login.status_code == 503


# --- 10. Deployment endpoints, CORS, and env-var MySQL config without .env ---
def test_root_health_cors_and_cloud_env_mysql(monkeypatch, tmp_path):
    r_root = client.get("/", headers={"Origin": "https://25a31a4485-coder.github.io"})
    assert r_root.status_code == 200
    assert r_root.json()["status"] == "online"
    assert r_root.json()["documentation"] == "/docs"
    assert r_root.headers.get("access-control-allow-origin") == "https://25a31a4485-coder.github.io"

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    assert client.get("/docs").status_code == 200

    # Simulate Render environment where no .env file exists on disk, using OS env vars instead
    from backend import config as cfg_mod
    from backend.database import DatabaseManager

    missing_env = tmp_path / "missing.env"
    monkeypatch.setattr(cfg_mod, "ROOT_ENV_FILE", missing_env)
    monkeypatch.setattr(cfg_mod, "BACKEND_ENV_FILE", missing_env)

    # Placeholder MYSQL_HOST should report host error, NOT missing .env
    monkeypatch.setenv("MYSQL_HOST", "Cloud database host")
    monkeypatch.setenv("MYSQL_PASSWORD", "some-secret")
    mgr = DatabaseManager()
    mgr.init_pool()
    assert mgr._last_error is not None
    assert "placeholder" in mgr._last_error
    assert "No .env file found" not in mgr._last_error
    cfg_mod.get_settings.cache_clear()


# --- 11. Browse Photos attachments: StudentShield, Assistant, serving, and validation ---
def test_browse_photos_studentshield_assistant_and_validation():
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    img[20:80, 20:80] = (40, 140, 220)
    ok_png, png_bytes = cv2.imencode(".png", img)
    ok_jpg, jpg_bytes = cv2.imencode(".jpg", img)
    ok_webp, webp_bytes = cv2.imencode(".webp", img)
    assert ok_png and ok_jpg and ok_webp

    # 1. StudentShield with text + PNG photo
    r_ss_both = client.post(
        "/api/studentshield/analyze-with-photo",
        data={
            "text": "Google Internship selected! Pay Rs 500 registration fee at http://google-intern-confirm.xyz",
            "output_language": "en",
        },
        files={"photo": ("offer.png", png_bytes.tobytes(), "image/png")},
    )
    assert r_ss_both.status_code == 200
    body_both = r_ss_both.json()
    assert body_both["attachment"]["filename"] == "offer.png"
    assert body_both["attachment"]["width"] == 100
    assert body_both["risk_assessment"]["risk_level"] in {"High Risk", "Critical Risk"}
    att_res = client.get(body_both["attachment"]["url"])
    assert att_res.status_code == 200
    assert att_res.headers.get("content-type") == "image/png"
    assert att_res.headers.get("x-content-type-options") == "nosniff"

    # 2. StudentShield with photo-only (WEBP, no text)
    r_ss_img = client.post(
        "/api/studentshield/analyze-with-photo",
        data={"text": "", "output_language": "en"},
        files={"photo": ("screenshot.webp", webp_bytes.tobytes(), "image/webp")},
    )
    assert r_ss_img.status_code == 200
    assert r_ss_img.json()["attachment"]["filename"] == "screenshot.webp"
    assert client.get(r_ss_img.json()["attachment"]["url"]).status_code == 200

    # 3. StudentShield with neither text nor photo -> 422
    r_ss_empty = client.post(
        "/api/studentshield/analyze-with-photo",
        data={"text": "", "output_language": "en"},
    )
    assert r_ss_empty.status_code == 422

    # 4. Assistant chat with text + JPG photo AND photo-only
    r_chat_photo = client.post(
        "/api/assistant/chat-with-photo",
        data={"message": "Is this internship screenshot genuine?", "output_language": "en"},
        files={"photo": ("letter.jpg", jpg_bytes.tobytes(), "image/jpeg")},
    )
    assert r_chat_photo.status_code == 200
    chat_body = r_chat_photo.json()
    assert chat_body["attachment"]["filename"] == "letter.jpg"
    assert "100x100" in chat_body["reply"]
    assert client.get(chat_body["attachment"]["url"]).status_code == 200

    r_chat_only_photo = client.post(
        "/api/assistant/chat-with-photo",
        data={"message": "", "output_language": "hi"},
        files={"photo": ("only.png", png_bytes.tobytes(), "image/png")},
    )
    assert r_chat_only_photo.status_code == 200
    assert r_chat_only_photo.json()["attachment"]["filename"] == "only.png"

    # 5. Spoofed / invalid image format & path traversal rejection
    r_bad_ext = client.post(
        "/api/studentshield/analyze-with-photo",
        data={"text": "", "output_language": "en"},
        files={"photo": ("script.exe", b"MZ-not-an-image", "application/octet-stream")},
    )
    assert r_bad_ext.status_code == 400

    r_corrupt_jpg = client.post(
        "/api/assistant/chat-with-photo",
        data={"message": "check", "output_language": "en"},
        files={"photo": ("corrupt.jpg", b"not-real-jpeg-bytes", "image/jpeg")},
    )
    assert r_corrupt_jpg.status_code == 400

    assert client.get("/api/attachments/studentshield/..%2F.env").status_code == 404
    assert client.get("/api/attachments/unknown/abc.png").status_code == 404


# --- 12. Performance headers and background job endpoints ---
def test_background_jobs_audio_image_and_timing_header():
    import time as pytime

    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "x-process-time-ms" in {k.lower() for k in r_root.headers.keys()}

    assert client.get("/api/jobs/nonexistent_job_id").status_code == 404

    # Submit image background job
    img = np.zeros((240, 320, 3), dtype=np.uint8)
    ok_png, png_bytes = cv2.imencode(".png", img)
    assert ok_png
    r_img_job = client.post(
        "/api/jobs/media",
        data={"media_kind": "image", "output_language": "en"},
        files={"file": ("bg.png", png_bytes.tobytes(), "image/png")},
    )
    assert r_img_job.status_code == 202
    img_job_id = r_img_job.json()["job_id"]
    img_status = None
    for _ in range(40):
        img_status = client.get(f"/api/jobs/{img_job_id}").json()
        if img_status["status"] in {"completed", "failed"}:
            break
        pytime.sleep(0.05)
    assert img_status and img_status["status"] == "completed"
    assert img_status["result"]["media_type"] == "image"
    assert img_status["result"]["processing_time_ms"] >= 0

    # Submit audio background job
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        samples = (np.sin(np.linspace(0, 100, 16000)) * 12000).astype(np.int16)
        wf.writeframes(samples.tobytes())
    r_aud_job = client.post(
        "/api/jobs/audio",
        data={"output_language": "en"},
        files={"file": ("bg.wav", buf.getvalue(), "audio/wav")},
    )
    assert r_aud_job.status_code == 202
    aud_job_id = r_aud_job.json()["job_id"]
    aud_status = None
    for _ in range(40):
        aud_status = client.get(f"/api/jobs/{aud_job_id}").json()
        if aud_status["status"] in {"completed", "failed"}:
            break
        pytime.sleep(0.05)
    assert aud_status and aud_status["status"] == "completed"
    assert aud_status["result"]["duration_seconds"] > 0.9
    assert aud_status["result"]["processing_time_ms"] >= 0


# --- 13. ML pipeline utilities, model status/metrics endpoints, and admin security ---
def test_ml_pipeline_and_model_management_endpoints():
    import pandas as pd
    from ml.datasets.registry import inspect_all_datasets
    from ml.evaluation.metrics import compute_classification_metrics, compute_eer
    from ml.preprocessing.cleaners import clean_text_dataframe

    # Preprocessing deduplication & label validation
    raw_df = pd.DataFrame({
        "text": ["  Breaking scam alert!  ", "Breaking scam alert!", "Genuine govt update here", "x", "Bad label row"],
        "label": [1, 1, 0, 0, 99],
    })
    cleaned = clean_text_dataframe(raw_df, "text", "label", valid_labels={0, 1}, min_chars=5)
    assert cleaned["valid_rows"] == 2
    assert cleaned["duplicates_removed"] == 1

    # Evaluation metrics & EER
    y_t = np.array([0, 0, 1, 1])
    y_p = np.array([0, 0, 1, 1])
    y_s = np.array([0.1, 0.2, 0.85, 0.92])
    m = compute_classification_metrics(y_t, y_p, y_prob=y_s)
    assert m["accuracy"] == 1.0
    assert compute_eer(y_t, y_s) == 0.0

    # Dataset registry check (never fabricates gated audio/image datasets)
    reg = inspect_all_datasets()
    assert reg["datasets"]["fake_news"]["available_locally"] is True
    assert reg["datasets"]["scam_links"]["available_locally"] is True

    # Model management API endpoints
    r_status = client.get("/api/models/status")
    assert r_status.status_code == 200
    names = {x["model_name"] for x in r_status.json()["models"]}
    assert {"fake_news", "scam_links", "studentshield", "deepfake_audio", "deepfake_media"} <= names

    r_metrics = client.get("/api/models/metrics")
    assert r_metrics.status_code == 200
    assert r_metrics.json()["available"] is True

    # Admin retrain endpoint must reject unauthenticated callers
    assert client.post("/api/admin/models/retrain").status_code == 401
