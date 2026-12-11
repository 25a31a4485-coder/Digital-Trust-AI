"""Module 3: Scam Link and Phishing Detection."""

from datetime import datetime, timezone
import ipaddress
import math
import re
import threading
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
import joblib
import numpy as np

from backend.config import get_settings
from backend.database import DatabaseUnavailableError, db
from backend.modules.explainable_ai.service import explain_signal_metrics, explain_tabular_tree_model
from backend.modules.risk_engine.engine import assess_unified_risk
from backend.schemas.common import ExplanationBlock, UnifiedRiskAssessment
from backend.utils.security import validate_external_url
from ml.inference.loader import resolve_model_path

URL_FEATURE_NAMES = [
    "url_length",
    "hostname_length",
    "path_length",
    "dot_count",
    "hyphen_count",
    "at_symbol",
    "digit_ratio",
    "special_char_count",
    "subdomain_count",
    "uses_https",
    "is_ip_based",
    "suspicious_tld",
    "has_phishing_keyword",
    "domain_entropy",
    "brand_impersonation_score",
]

FEATURE_DESCRIPTIONS = {
    "url_length": "Total URL character length",
    "hostname_length": "Domain/hostname character length",
    "path_length": "Path and query character length",
    "dot_count": "Number of dots in URL",
    "hyphen_count": "Number of hyphens in hostname (often used in lookalike domains)",
    "at_symbol": "Presence of '@' symbol used to obscure destination",
    "digit_ratio": "Proportion of digits in hostname",
    "special_char_count": "Count of special characters (?, =, &, %, _, ~)",
    "subdomain_count": "Number of subdomain levels",
    "uses_https": "Whether URL uses HTTPS (1) vs HTTP (0)",
    "is_ip_based": "Whether host is a raw IP address instead of a domain",
    "suspicious_tld": "Whether TLD is frequently abused in phishing campaigns",
    "has_phishing_keyword": "Presence of urgent/credential phishing keywords in URL",
    "domain_entropy": "Shannon entropy of hostname characters",
    "brand_impersonation_score": "Similarity/impersonation signal against protected brands",
}

SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "click", "link", "work", "support",
    "vip", "club", "online", "site", "website", "icu", "cam", "buzz", "rest",
}

PHISHING_URL_KEYWORDS = {
    "login", "verify", "secure", "account", "update", "confirm", "banking", "kyc",
    "otp", "signin", "wallet", "upi", "refund", "claim", "reward", "scholarship",
    "hallticket", "admitcard", "internship", "career", "password", "suspend",
}

PROTECTED_BRANDS: Dict[str, List[str]] = {
    "Google": ["google.com", "careers.google.com", "buildyourfuture.withgoogle.com"],
    "Microsoft": ["microsoft.com", "careers.microsoft.com"],
    "TCS": ["tcs.com", "nextstep.tcs.com"],
    "Infosys": ["infosys.com", "infytq.infosys.com"],
    "Amazon": ["amazon.com", "amazon.in", "amazon.jobs"],
    "SBI": ["onlinesbi.sbi", "sbi.co.in"],
    "HDFC Bank": ["hdfcbank.com"],
    "ICICI Bank": ["icicibank.com"],
    "PayPal": ["paypal.com"],
    "UIDAI / Aadhaar": ["uidai.gov.in", "myaadhaar.uidai.gov.in"],
    "AICTE": ["aicte-india.org", "internship.aicte-india.org"],
    "National Scholarship Portal": ["scholarships.gov.in"],
    "NPCI / UPI": ["npci.org.in"],
}

_URL_LOCK = threading.Lock()
_URL_MODEL_CACHE: Optional[Dict[str, Any]] = None
_URL_MODEL_CHECKED = False


def _shannon_entropy(value: str) -> float:
    if not value:
        return 0.0
    freq = {ch: value.count(ch) for ch in set(value)}
    length = len(value)
    return -sum((c / length) * math.log2(c / length) for c in freq.values())


def _detect_brand_impersonation(hostname: str, full_url: str) -> Tuple[Optional[str], float]:
    host = hostname.lower()
    lower_url = full_url.lower()
    for brand, official_domains in PROTECTED_BRANDS.items():
        if any(host == dom or host.endswith("." + dom) for dom in official_domains):
            return None, 0.0
        brand_key = brand.lower().split("/")[0].split()[0]
        if brand_key in host:
            return brand, 1.0
        if brand_key in lower_url and not any(dom in host for dom in official_domains):
            return brand, 0.65
    return None, 0.0


def extract_url_features(normalized_url: str, hostname: str) -> Tuple[np.ndarray, Dict[str, Any]]:
    parsed = urlparse(normalized_url)
    path_and_query = (parsed.path or "") + ("?" + parsed.query if parsed.query else "")
    is_ip = 0
    try:
        ipaddress.ip_address(hostname)
        is_ip = 1
    except ValueError:
        pass

    parts = [p for p in hostname.split(".") if p]
    tld = parts[-1] if parts else ""
    subdomain_count = max(0, len(parts) - 2) if not is_ip else 0
    digits = sum(ch.isdigit() for ch in hostname)
    digit_ratio = digits / max(1, len(hostname))
    special_chars = sum(normalized_url.count(c) for c in ["?", "=", "&", "%", "_", "~", "@", ";"])
    lower_url = normalized_url.lower()
    kw_hits = [kw for kw in PHISHING_URL_KEYWORDS if kw in lower_url]
    brand_target, brand_score = _detect_brand_impersonation(hostname, normalized_url)

    feature_dict = {
        "url_length": float(len(normalized_url)),
        "hostname_length": float(len(hostname)),
        "path_length": float(len(path_and_query)),
        "dot_count": float(normalized_url.count(".")),
        "hyphen_count": float(hostname.count("-")),
        "at_symbol": float(1 if "@" in normalized_url else 0),
        "digit_ratio": round(float(digit_ratio), 4),
        "special_char_count": float(special_chars),
        "subdomain_count": float(subdomain_count),
        "uses_https": float(1 if parsed.scheme == "https" else 0),
        "is_ip_based": float(is_ip),
        "suspicious_tld": float(1 if tld in SUSPICIOUS_TLDS else 0),
        "has_phishing_keyword": float(1 if kw_hits else 0),
        "domain_entropy": round(float(_shannon_entropy(hostname)), 4),
        "brand_impersonation_score": float(brand_score),
    }
    vector = np.array([[feature_dict[k] for k in URL_FEATURE_NAMES]], dtype=np.float64)
    meta = {
        "feature_dict": feature_dict,
        "keyword_hits": kw_hits,
        "brand_impersonation_target": brand_target,
        "tld": tld,
    }
    return vector, meta


def load_url_model(force_reload: bool = False) -> Optional[Dict[str, Any]]:
    global _URL_MODEL_CACHE, _URL_MODEL_CHECKED
    if not force_reload and _URL_MODEL_CHECKED:
        return _URL_MODEL_CACHE
    with _URL_LOCK:
        if not force_reload and _URL_MODEL_CHECKED:
            return _URL_MODEL_CACHE
        model_path = resolve_model_path("url_phishing_model.joblib")
        _URL_MODEL_CACHE = joblib.load(model_path) if model_path else None
        _URL_MODEL_CHECKED = True
    return _URL_MODEL_CACHE


def _check_local_threat_db(normalized_url: str, hostname: str) -> List[Dict[str, Any]]:
    matches: List[Dict[str, Any]] = []
    try:
        rows = db.fetch_all(
            """
            SELECT indicator_type, indicator_value, threat_category, severity, source_name, source_reference
            FROM threat_database
            WHERE is_active = 1
              AND ((indicator_type = 'domain' AND indicator_value = %s)
                   OR (indicator_type = 'url' AND indicator_value = %s))
            """,
            (hostname, normalized_url[:512]),
        )
        matches.extend(rows)
    except DatabaseUnavailableError:
        pass
    return matches


def _check_google_safe_browsing(url: str) -> Optional[Dict[str, Any]]:
    api_key = get_settings().GOOGLE_SAFE_BROWSING_API_KEY
    if not api_key:
        return None
    endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={api_key}"
    payload = {
        "client": {"clientId": "digital-trust-ai", "clientVersion": "1.0.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(endpoint, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                return {"checked": True, "matches": data.get("matches", [])}
            return {"checked": False, "error": f"HTTP {resp.status_code}"}
    except Exception as exc:
        return {"checked": False, "error": str(exc)}


def analyze_url(raw_url: str, output_language: str = "en") -> Dict[str, Any]:
    """Perform SSRF-safe lexical, ML, SHAP, and threat-intelligence analysis on a URL."""
    normalized_url, hostname, ssrf_blocked = validate_external_url(raw_url, resolve_dns=True)
    features_vec, meta = extract_url_features(normalized_url, hostname)
    fdict = meta["feature_dict"]

    local_matches = _check_local_threat_db(normalized_url, hostname)
    gsb_result = _check_google_safe_browsing(normalized_url) if not ssrf_blocked else None
    gsb_hits = (gsb_result or {}).get("matches", [])
    threat_intel_hit = bool(local_matches or gsb_hits)

    threat_sources: List[Dict[str, Any]] = []
    for row in local_matches:
        threat_sources.append({
            "source": row["source_name"],
            "category": row["threat_category"],
            "severity": row["severity"],
            "indicator": row["indicator_value"],
        })
    for m in gsb_hits:
        threat_sources.append({
            "source": "Google Safe Browsing",
            "category": m.get("threatType", "SOCIAL_ENGINEERING"),
            "severity": "Critical",
            "indicator": normalized_url,
        })

    model_bundle = load_url_model()
    phishing_prob: Optional[float] = None
    model_version = "url-untrained-0.0"
    explanations: List[ExplanationBlock] = []

    if model_bundle is not None:
        clf = model_bundle["model"]
        model_version = model_bundle.get("version", "url-rf-1.0")
        proba = clf.predict_proba(features_vec)[0]
        phishing_prob = float(proba[1])
        explanations.append(
            explain_tabular_tree_model(
                model=clf,
                feature_vector=features_vec,
                feature_names=URL_FEATURE_NAMES,
                feature_descriptions=FEATURE_DESCRIPTIONS,
                output_lang=output_language,
            )
        )
    else:
        explanations.append(
            explain_signal_metrics(
                method="FeatureImportance",
                metrics=[
                    {
                        "name": k,
                        "impact": float(v),
                        "direction": "increases_risk" if k in {"is_ip_based", "suspicious_tld", "brand_impersonation_score", "at_symbol"} and v > 0 else "neutral",
                        "description": f"{FEATURE_DESCRIPTIONS[k]} = {v}",
                    }
                    for k, v in fdict.items()
                    if v > 0
                ],
                summary="Trained URL classifier artifact not found; displaying extracted structural URL indicators only.",
                limitations="Run training/train/train_url_model.py to enable calibrated Random Forest / XGBoost predictions and SHAP values.",
            )
        )

    suspicious_chars_reasons: List[str] = []
    if ssrf_blocked:
        suspicious_chars_reasons.append("Private, loopback, or internal network host detected (SSRF blocked).")
    if fdict["is_ip_based"]:
        suspicious_chars_reasons.append("Raw IP address used instead of registered domain name.")
    if not fdict["uses_https"]:
        suspicious_chars_reasons.append("No HTTPS transport encryption.")
    if fdict["brand_impersonation_score"] > 0:
        suspicious_chars_reasons.append(
            f"Possible brand impersonation targeting '{meta['brand_impersonation_target']}' on unofficial domain '{hostname}'."
        )
    if fdict["suspicious_tld"]:
        suspicious_chars_reasons.append(f"High-abuse top-level domain (.{meta['tld']}).")
    if fdict["subdomain_count"] >= 3:
        suspicious_chars_reasons.append(f"Excessive subdomain nesting ({int(fdict['subdomain_count'])} levels).")
    if fdict["at_symbol"]:
        suspicious_chars_reasons.append("Contains '@' symbol which can mask the true destination host.")
    if meta["keyword_hits"]:
        suspicious_chars_reasons.append(f"Phishing-associated URL keywords: {', '.join(meta['keyword_hits'][:5])}.")
    if threat_intel_hit:
        suspicious_chars_reasons.append("Matched known malicious indicator in threat intelligence database.")

    if ssrf_blocked or threat_intel_hit or (phishing_prob is not None and phishing_prob >= 0.65):
        verdict = "Potentially misleading"
    elif model_bundle is None and not suspicious_chars_reasons:
        verdict = "Inconclusive"
    else:
        verdict = "Likely reliable" if (phishing_prob is not None and phishing_prob < 0.38 and not suspicious_chars_reasons) else "Potentially misleading" if suspicious_chars_reasons else "Likely reliable"

    risk = assess_unified_risk(
        module_type="scam_link",
        prediction_label=verdict,
        calibrated_probability=phishing_prob,
        output_language=output_language,
        threat_intel_hit=threat_intel_hit,
        ssrf_blocked=ssrf_blocked,
        key_signals=suspicious_chars_reasons or ["No structural phishing indicators detected"],
        recommendation_keys=["rec_no_open_link", "rec_no_otp", "rec_verify_official"],
        module_signals={
            "phishing_probability": phishing_prob,
            "threat_intel_match": threat_intel_hit,
            "ssrf_blocked": ssrf_blocked,
            "model_trained": model_bundle is not None,
        },
        model_trained=model_bundle is not None,
    )

    return {
        "submitted_url": raw_url,
        "normalized_url": normalized_url,
        "normalized_domain": hostname,
        "uses_https": bool(fdict["uses_https"]),
        "is_ip_based": bool(fdict["is_ip_based"]),
        "url_length": int(fdict["url_length"]),
        "subdomain_count": int(fdict["subdomain_count"]),
        "special_char_count": int(fdict["special_char_count"]),
        "brand_impersonation_target": meta["brand_impersonation_target"],
        "ssrf_blocked": ssrf_blocked,
        "threat_intel_match": threat_intel_hit,
        "threat_intel_sources": threat_sources,
        "google_safe_browsing_status": gsb_result or {"checked": False, "reason": "API key not configured"},
        "suspicious_characteristics": suspicious_chars_reasons,
        "features": fdict,
        "phishing_probability": round(phishing_prob, 4) if phishing_prob is not None else None,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "model_version": model_version,
        "risk_assessment": risk,
        "explanations": explanations,
    }
