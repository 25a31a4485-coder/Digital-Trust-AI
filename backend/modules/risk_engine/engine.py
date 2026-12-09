"""Unified AI Risk Analysis Engine.

Combines model predictions, calibrated probabilities, threat intelligence hits,
fact-checking stances, and deterministic security overrides using configurable
rules — never naively averaging unrelated model scores.
"""

from typing import Any, Dict, List, Optional

from backend.modules.multilingual.service import (
    build_localized_summary,
    localize_recommendations,
)
from backend.schemas.common import RiskLevel, UnifiedRiskAssessment

RISK_RULES = {
    "critical_threshold": 0.85,
    "high_threshold": 0.65,
    "medium_threshold": 0.38,
    "inconclusive_band_low": 0.42,
    "inconclusive_band_high": 0.58,
}


def assess_unified_risk(
    module_type: str,
    prediction_label: str,
    calibrated_probability: Optional[float],
    output_language: str = "en",
    threat_intel_hit: bool = False,
    ssrf_blocked: bool = False,
    fact_check_status: Optional[str] = None,
    payment_request_risk: bool = False,
    official_domain_verified: Optional[bool] = None,
    key_signals: Optional[List[str]] = None,
    recommendation_keys: Optional[List[str]] = None,
    module_signals: Optional[Dict[str, Any]] = None,
    model_trained: bool = True,
) -> UnifiedRiskAssessment:
    """Synthesize multi-module signals into a transparent risk level and rule trace."""
    signals = key_signals or []
    rule_trace: List[str] = []
    score = calibrated_probability

    if not model_trained and not threat_intel_hit and not ssrf_blocked and fact_check_status is None:
        risk_level: RiskLevel = "Inconclusive"
        rule_trace.append("No trained dataset model weights or external threat hit available -> Inconclusive.")
    elif ssrf_blocked:
        risk_level = "Critical Risk"
        score = max(score or 0.0, 0.95)
        rule_trace.append("Rule override: URL targets private/loopback/internal network address (SSRF guard) -> Critical Risk.")
    elif threat_intel_hit:
        risk_level = "Critical Risk"
        score = max(score or 0.0, 0.92)
        rule_trace.append("Rule override: Active match in threat intelligence database -> Critical Risk.")
    elif fact_check_status == "Contradicted":
        score = max(score or 0.0, 0.78)
        risk_level = "High Risk" if score < RISK_RULES["critical_threshold"] else "Critical Risk"
        rule_trace.append("Fact-check evidence contradicts claim -> escalated risk.")
    elif fact_check_status == "Supported" and (score is None or score < 0.65):
        risk_level = "Low Risk"
        score = min(score if score is not None else 0.15, 0.25)
        rule_trace.append("Fact-check evidence supports claim without high-risk signals -> Low Risk.")
    elif payment_request_risk and official_domain_verified is False:
        score = max(score or 0.0, 0.86)
        risk_level = "Critical Risk"
        rule_trace.append("StudentShield rule: Payment/fee demand paired with unverified/impersonating domain -> Critical Risk.")
    elif score is None:
        risk_level = "Inconclusive"
        rule_trace.append("No calibrated probability available -> Inconclusive.")
    elif prediction_label in {"Insufficient evidence", "Inconclusive"}:
        risk_level = "Inconclusive"
        rule_trace.append("Model/evidence abstained due to insufficient signal -> Inconclusive.")
    elif score >= RISK_RULES["critical_threshold"]:
        risk_level = "Critical Risk"
        rule_trace.append(f"Calibrated risk score {score:.3f} >= {RISK_RULES['critical_threshold']} -> Critical Risk.")
    elif score >= RISK_RULES["high_threshold"]:
        risk_level = "High Risk"
        rule_trace.append(f"Calibrated risk score {score:.3f} >= {RISK_RULES['high_threshold']} -> High Risk.")
    elif score >= RISK_RULES["medium_threshold"]:
        risk_level = "Medium Risk"
        rule_trace.append(f"Calibrated risk score {score:.3f} >= {RISK_RULES['medium_threshold']} -> Medium Risk.")
    else:
        risk_level = "Low Risk"
        rule_trace.append(f"Calibrated risk score {score:.3f} < {RISK_RULES['medium_threshold']} -> Low Risk.")

    rec_keys = recommendation_keys or ["rec_verify_official", "rec_report_cyber"]
    localized_recs = localize_recommendations(rec_keys, output_language)
    summary = build_localized_summary(
        lang=output_language,
        risk_level=risk_level,
        verdict=prediction_label,
        probability=score,
        signals=signals,
    )

    return UnifiedRiskAssessment(
        risk_level=risk_level,
        risk_score=round(float(score), 4) if score is not None else None,
        calibrated_confidence=round(float(calibrated_probability), 4) if calibrated_probability is not None else None,
        prediction_label=prediction_label,
        summary=summary,
        safety_recommendations=localized_recs,
        module_signals=module_signals or {"module": module_type},
        rule_trace=rule_trace,
    )
