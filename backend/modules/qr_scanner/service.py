"""Module 7: QR Code Scam Scanner — OpenCV + Pyzbar decoding, UPI inspection, URL routing."""

from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np

from backend.modules.explainable_ai.service import explain_signal_metrics
from backend.modules.risk_engine.engine import assess_unified_risk
from backend.modules.scam_links.service import analyze_url

try:
    from pyzbar.pyzbar import decode as pyzbar_decode
except Exception:  # pragma: no cover - optional native DLL fallback
    pyzbar_decode = None


def _decode_qr_image(image_path: Path) -> Optional[str]:
    img = cv2.imread(str(image_path))
    if img is None:
        return None

    variants = [img]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    variants.append(gray)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variants.append(thresh)

    # 1. Try pyzbar if available
    if pyzbar_decode is not None:
        for variant in variants:
            decoded = pyzbar_decode(variant)
            for item in decoded:
                text = item.data.decode("utf-8", errors="replace").strip()
                if text:
                    return text

    # 2. Try OpenCV QRCodeDetector (normal + upscaled)
    detector = cv2.QRCodeDetector()
    for variant in variants + [cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)]:
        data, _, _ = detector.detectAndDecode(variant)
        if data and data.strip():
            return data.strip()

    return None


def _parse_upi_uri(payload: str) -> Dict[str, Any]:
    parsed = urlparse(payload)
    params = parse_qs(parsed.query)
    return {
        "payee_vpa": params.get("pa", [None])[0],
        "payee_name": params.get("pn", [None])[0],
        "amount": params.get("am", [None])[0],
        "currency": params.get("cu", ["INR"])[0],
        "transaction_note": params.get("tn", [None])[0],
        "merchant_code": params.get("mc", [None])[0],
        "mode": params.get("mode", [None])[0],
    }


def analyze_qr_image(image_path: Path, output_language: str = "en") -> Dict[str, Any]:
    """Decode QR code safely without redirecting, inspect UPI/URL payload, and assess risk."""
    payload = _decode_qr_image(image_path)
    if payload is None:
        risk = assess_unified_risk(
            module_type="qr_scanner",
            prediction_label="Inconclusive",
            calibrated_probability=None,
            output_language=output_language,
            key_signals=["Could not detect or decode a readable QR code from the uploaded image"],
            recommendation_keys=["rec_verify_official"],
            model_trained=False,
        )
        return {
            "decoded": False,
            "decoded_payload": None,
            "payload_type": "decode_failed",
            "extracted_url": None,
            "upi_details": None,
            "url_analysis": None,
            "suspicious_indicators": ["No readable QR matrix detected. Ensure image is clear and uncropped."],
            "risk_assessment": risk,
            "explanations": [
                explain_signal_metrics(
                    method="ForensicSignals",
                    metrics=[],
                    summary="QR decoding failed; no payload could be extracted.",
                    limitations="A failed decode does not certify safety or risk.",
                )
            ],
        }

    lower = payload.lower()
    suspicious_indicators: List[str] = []
    payload_type = "text"
    extracted_url: Optional[str] = None
    upi_details: Optional[Dict[str, Any]] = None
    url_analysis: Optional[Dict[str, Any]] = None

    if lower.startswith("upi://pay"):
        payload_type = "upi_payment"
        upi_details = _parse_upi_uri(payload)
        suspicious_indicators.append(
            "UPI payment QR detected. Never scan or approve a QR code to 'receive' money — QR payment requests only debit your account."
        )
        if not upi_details.get("payee_name"):
            suspicious_indicators.append("Missing payee display name (pn) in UPI URI.")
        if upi_details.get("amount"):
            suspicious_indicators.append(f"Pre-filled payment amount detected: {upi_details['amount']} {upi_details.get('currency', 'INR')}.")
        risk_prob = 0.55 if not upi_details.get("payee_name") else 0.42
        risk = assess_unified_risk(
            module_type="qr_scanner",
            prediction_label="Potentially misleading" if risk_prob >= 0.5 else "Likely reliable",
            calibrated_probability=risk_prob,
            output_language=output_language,
            key_signals=suspicious_indicators,
            recommendation_keys=["rec_qr_upi", "rec_never_pay", "rec_report_cyber"],
            module_signals={"payload_type": "upi_payment", "upi_details": upi_details},
            model_trained=True,
        )
        explanations = [
            explain_signal_metrics(
                method="FeatureImportance",
                metrics=[
                    {"name": "upi_payment_uri", "impact": 0.5, "direction": "increases_risk", "description": f"Decoded UPI payee VPA: {upi_details.get('payee_vpa') or 'unknown'}"},
                ],
                summary="Decoded UPI payment request parameters. Verify recipient identity before authorizing payment.",
                limitations="UPI QR decoding validates payload structure only; it cannot verify real-world merchant legitimacy.",
            )
        ]
    elif lower.startswith("http://") or lower.startswith("https://") or ("." in payload and " " not in payload and len(payload) < 2048 and not lower.startswith("wifi:")):
        payload_type = "url"
        extracted_url = payload
        url_analysis = analyze_url(payload, output_language=output_language)
        suspicious_indicators.extend(url_analysis["suspicious_characteristics"])
        risk = url_analysis["risk_assessment"]
        explanations = url_analysis["explanations"]
    elif lower.startswith("wifi:"):
        payload_type = "wifi"
        suspicious_indicators.append("Wi-Fi configuration QR detected. Connecting to unknown networks risks traffic interception.")
        risk = assess_unified_risk(
            module_type="qr_scanner",
            prediction_label="Potentially misleading",
            calibrated_probability=0.45,
            output_language=output_language,
            key_signals=suspicious_indicators,
            recommendation_keys=["rec_verify_official"],
            model_trained=True,
        )
        explanations = [
            explain_signal_metrics(
                method="FeatureImportance",
                metrics=[{"name": "wifi_qr", "impact": 0.45, "direction": "increases_risk", "description": "QR embeds Wi-Fi network credentials."}],
                summary="Wi-Fi QR code decoded; verify the network owner before connecting.",
                limitations="Network trustworthiness cannot be determined solely from QR text.",
            )
        ]
    else:
        if lower.startswith("begin:vcard"):
            payload_type = "contact"
        risk = assess_unified_risk(
            module_type="qr_scanner",
            prediction_label="Likely reliable",
            calibrated_probability=0.18,
            output_language=output_language,
            key_signals=["Plain text / non-URL QR payload decoded safely"],
            recommendation_keys=["rec_verify_official"],
            model_trained=True,
        )
        explanations = [
            explain_signal_metrics(
                method="FeatureImportance",
                metrics=[{"name": "plain_payload", "impact": 0.18, "direction": "decreases_risk", "description": "Payload does not contain an executable URL or payment URI."}],
                summary="Plain-text QR payload decoded without URL or payment redirect.",
                limitations="Readable QR text may still contain social-engineering instructions.",
            )
        ]

    return {
        "decoded": True,
        "decoded_payload": payload,
        "payload_type": payload_type,
        "extracted_url": extracted_url,
        "upi_details": upi_details,
        "url_analysis": url_analysis,
        "suspicious_indicators": suspicious_indicators,
        "safety_note": "A readable QR code does not guarantee safety. Digital Trust AI never opens or redirects decoded destinations automatically.",
        "risk_assessment": risk,
        "explanations": explanations,
    }
