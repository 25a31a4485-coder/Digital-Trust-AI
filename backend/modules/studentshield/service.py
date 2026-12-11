"""Module 11: StudentShield AI — Internship, Job, Scholarship, and Academic Scam Protection."""

import logging
import re
import threading
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import joblib

from backend.config import get_settings
from backend.modules.explainable_ai.service import explain_linear_text_model, explain_signal_metrics
from backend.modules.fact_checking.service import verify_claim
from backend.modules.multilingual.service import detect_language
from backend.modules.risk_engine.engine import assess_unified_risk
from backend.modules.scam_links.service import analyze_url
from ml.inference.loader import resolve_model_path

logger = logging.getLogger("digital_trust.studentshield")

_STUDENT_LOCK = threading.Lock()
_STUDENT_MODEL_CACHE: Optional[Dict[str, Any]] = None
_STUDENT_MODEL_CHECKED = False

OFFICIAL_ORG_DOMAINS: Dict[str, List[str]] = {
    "Google": ["google.com", "careers.google.com", "buildyourfuture.withgoogle.com"],
    "Microsoft": ["microsoft.com", "careers.microsoft.com"],
    "TCS": ["tcs.com", "nextstep.tcs.com", "on.tcs.com"],
    "Infosys": ["infosys.com", "infytq.infosys.com"],
    "Wipro": ["wipro.com", "careers.wipro.com"],
    "Amazon": ["amazon.com", "amazon.jobs", "amazon.in"],
    "AICTE": ["aicte-india.org", "internship.aicte-india.org"],
    "UGC": ["ugc.gov.in", "ugc.ac.in"],
    "National Scholarship Portal": ["scholarships.gov.in"],
    "NPTEL": ["nptel.ac.in", "swayam.gov.in"],
    "ISRO": ["isro.gov.in"],
    "DRDO": ["drdo.gov.in"],
}

PAYMENT_PATTERNS = re.compile(
    r"(?:₹|rs\.?|inr|\$)\s*\d+|registration\s*fee|security\s*deposit|confirm\s*your\s*seat|"
    r"training\s*fee|processing\s*fee|pay\s*(?:now|via\s*upi)|laptop\s*deposit|offer\s*letter\s*fee",
    re.IGNORECASE,
)

OFFICIAL_FEE_CONTEXT_PATTERNS = re.compile(
    r"(\.gov\.in|\.ac\.in|\.edu\.in|examination\s*portal|university\s*semester\s*fee|nptel\s*exam\s*registration|swayam\.gov\.in|gate\.iit)",
    re.IGNORECASE,
)

URGENCY_AND_IMPERSONATION_PATTERNS = re.compile(
    r"(pay\s*within\s*\d+\s*hours?|limited\s*seats|without\s*interview|direct\s*joining|"
    r"guaranteed\s*(?:placement|job|internship)|whatsapp\s*(?:hr|recruiter)|gmail\.com|yahoo\.com)",
    re.IGNORECASE,
)


def load_student_model(force_reload: bool = False) -> Optional[Dict[str, Any]]:
    global _STUDENT_MODEL_CACHE, _STUDENT_MODEL_CHECKED
    if not force_reload and _STUDENT_MODEL_CHECKED:
        return _STUDENT_MODEL_CACHE
    with _STUDENT_LOCK:
        if not force_reload and _STUDENT_MODEL_CHECKED:
            return _STUDENT_MODEL_CACHE
        path = resolve_model_path("studentshield_model.joblib")
        _STUDENT_MODEL_CACHE = joblib.load(path) if path else None
        _STUDENT_MODEL_CHECKED = True
    return _STUDENT_MODEL_CACHE


def _detect_claimed_org(text: str) -> Optional[str]:
    lower = text.lower()
    for org in OFFICIAL_ORG_DOMAINS:
        if org.lower() in lower:
            return org
    return None


def _verify_embedded_urls(text: str, claimed_org: Optional[str], output_language: str) -> Tuple[List[Dict[str, Any]], Optional[bool]]:
    urls = re.findall(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+", text)
    results: List[Dict[str, Any]] = []
    domain_verified: Optional[bool] = None

    for raw_url in urls[:5]:
        try:
            res = analyze_url(raw_url, output_language=output_language)
            host = res["normalized_domain"]
            if claimed_org:
                official = OFFICIAL_ORG_DOMAINS.get(claimed_org, [])
                if any(host == d or host.endswith("." + d) for d in official):
                    domain_verified = True
                else:
                    domain_verified = False
            results.append({
                "url": raw_url,
                "domain": host,
                "risk_level": res["risk_assessment"].risk_level,
                "phishing_probability": res["phishing_probability"],
                "brand_impersonation_target": res["brand_impersonation_target"],
            })
        except Exception as exc:
            results.append({"url": raw_url, "error": str(exc)})

    if urls and domain_verified is None and claimed_org:
        domain_verified = False
    return results, domain_verified


def analyze_student_offer(
    text: str,
    output_language: str = "en",
    override_input_language: Optional[str] = None,
) -> Dict[str, Any]:
    """Analyze internship, job, scholarship, or exam notification for student-targeted scam signals."""
    lang_info = detect_language(text, override=override_input_language)
    claimed_org = _detect_claimed_org(text)
    payment_match = PAYMENT_PATTERNS.search(text)
    payment_detected = bool(payment_match)
    payment_amount_text = payment_match.group(0)[:64] if payment_match else None
    official_fee_context = bool(OFFICIAL_FEE_CONTEXT_PATTERNS.search(text))
    urgency_hits = URGENCY_AND_IMPERSONATION_PATTERNS.findall(text)

    url_reports, official_domain_verified = _verify_embedded_urls(text, claimed_org, output_language)
    fact_check = verify_claim(text, output_language=output_language, override_input_language=lang_info["language"] if lang_info["is_supported"] else None)

    suspicious_indicators: List[str] = []
    if claimed_org:
        suspicious_indicators.append(f"Claims association with '{claimed_org}'.")
    if payment_detected and not official_fee_context:
        suspicious_indicators.append(f"Requests fee/payment ('{payment_amount_text}') without verified official academic/government portal context.")
    elif payment_detected and official_fee_context:
        suspicious_indicators.append(f"Mentions fee ('{payment_amount_text}') in an exam/academic portal context — still verify the exact .gov.in/.ac.in domain before paying.")
    if official_domain_verified is False:
        suspicious_indicators.append(f"Embedded URL domain does not match official {claimed_org} recruitment domains.")
    elif official_domain_verified is True:
        suspicious_indicators.append(f"Embedded URL matches official {claimed_org} domain.")
    if urgency_hits:
        suspicious_indicators.append(f"Recruitment red-flag phrases detected: {', '.join(set(str(u) for u in urgency_hits))}.")
    if any(u.get("risk_level") in {"High Risk", "Critical Risk"} for u in url_reports):
        suspicious_indicators.append("Embedded link flagged as High/Critical Risk by Scam Link Engine.")

    model_bundle = load_student_model()
    model_confidence: Optional[float] = None
    scam_prob: Optional[float] = None
    category_prediction = "Unverified recruitment claim"
    model_version = "studentshield-untrained-0.0"
    explanations = list(fact_check["explanations"])

    if model_bundle is not None:
        pipeline = model_bundle["pipeline"]
        classes = list(pipeline.classes_)
        probs = pipeline.predict_proba([text])[0]
        top_idx = int(probs.argmax())
        category_prediction = str(classes[top_idx])
        model_confidence = float(probs[top_idx])
        model_version = model_bundle.get("version", "studentshield-tfidf-1.0")

        # Sum probability mass of non-genuine categories as calibrated scam risk probability
        scam_prob = float(sum(p for cls, p in zip(classes, probs) if not str(cls).startswith("Genuine")))

        vectorizer = pipeline.named_steps["tfidf"]
        classifier = pipeline.named_steps["clf"]
        text_exp = explain_linear_text_model(
            text=text,
            vectorizer=vectorizer,
            classifier=classifier,
            predict_proba_fn=lambda texts: pipeline.predict_proba(texts),
            class_names=classes,
            positive_class_idx=top_idx,
            output_lang=output_language,
            use_lime=True,
        )
        explanations.insert(0, text_exp)
    else:
        explanations.insert(
            0,
            explain_signal_metrics(
                method="FeatureImportance",
                metrics=[],
                summary="Model not trained or unavailable. Please complete model training.",
                limitations="Run python -m ml.training.pipeline --target studentshield to train on labeled student scam datasets.",
            ),
        )

    # Contextual guard: never mark fake solely because payment word appears on an official .gov.in/.ac.in exam notice
    payment_risk_flag = payment_detected and not official_fee_context
    if official_domain_verified is False and payment_risk_flag:
        if "Fake" not in category_prediction and "phishing" not in category_prediction.lower():
            category_prediction = "Fake internship indicators" if "intern" in text.lower() else "Suspicious job offer"

    risk = assess_unified_risk(
        module_type="student_shield",
        prediction_label=category_prediction,
        calibrated_probability=scam_prob,
        output_language=output_language,
        threat_intel_hit=any(u.get("risk_level") == "Critical Risk" for u in url_reports),
        payment_request_risk=payment_risk_flag,
        official_domain_verified=official_domain_verified,
        key_signals=suspicious_indicators or [f"Predicted category: {category_prediction}"],
        recommendation_keys=["rec_never_pay", "rec_verify_official", "rec_no_otp", "rec_report_cyber"],
        module_signals={
            "category_prediction": category_prediction,
            "claimed_organization": claimed_org,
            "payment_request_detected": payment_detected,
            "official_domain_verified": official_domain_verified,
            "model_trained": model_bundle is not None,
        },
        model_trained=model_bundle is not None,
    )

    return {
        "detected_language": lang_info,
        "category_prediction": category_prediction,
        "claimed_organization": claimed_org,
        "official_domains_for_org": OFFICIAL_ORG_DOMAINS.get(claimed_org, []) if claimed_org else [],
        "payment_request_detected": payment_detected,
        "payment_amount_text": payment_amount_text,
        "official_fee_context": official_fee_context,
        "official_domain_verified": official_domain_verified,
        "embedded_urls": url_reports,
        "suspicious_indicators": suspicious_indicators,
        "model_confidence": round(model_confidence, 4) if model_confidence is not None else None,
        "evidence": fact_check["supporting_evidence"] + fact_check["contradicting_evidence"],
        "model_version": model_version,
        "risk_assessment": risk,
        "explanations": explanations,
    }
