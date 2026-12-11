"""Module 1: Fake News & Misinformation Detection (Multilingual NLP + XAI + Fact-Check Evidence)."""

import logging
import re
import threading
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

from backend.config import get_settings
from backend.modules.explainable_ai.service import explain_linear_text_model, explain_signal_metrics
from backend.modules.fact_checking.service import verify_claim
from backend.modules.multilingual.service import detect_language
from backend.modules.risk_engine.engine import assess_unified_risk
from ml.inference.loader import resolve_model_path

logger = logging.getLogger("digital_trust.fake_news")

_NEWS_LOCK = threading.Lock()
_NEWS_MODEL_CACHE: Optional[Dict[str, Any]] = None
_NEWS_MODEL_CHECKED = False


def load_news_model(force_reload: bool = False) -> Optional[Dict[str, Any]]:
    global _NEWS_MODEL_CACHE, _NEWS_MODEL_CHECKED
    if not force_reload and _NEWS_MODEL_CHECKED:
        return _NEWS_MODEL_CACHE
    with _NEWS_LOCK:
        if not force_reload and _NEWS_MODEL_CHECKED:
            return _NEWS_MODEL_CACHE
        path = resolve_model_path("fake_news_model.joblib")
        _NEWS_MODEL_CACHE = joblib.load(path) if path else None
        _NEWS_MODEL_CHECKED = True
    return _NEWS_MODEL_CACHE


def _preprocess_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def _extract_urls(text: str) -> List[str]:
    return re.findall(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+", text or "")[:10]


def analyze_news(
    text: str,
    output_language: str = "en",
    override_input_language: Optional[str] = None,
) -> Dict[str, Any]:
    cleaned = _preprocess_text(text)
    lang_info = detect_language(cleaned, override=override_input_language)
    extracted_urls = _extract_urls(cleaned)

    fact_check_res = verify_claim(
        cleaned,
        output_language=output_language,
        override_input_language=lang_info["language"] if lang_info["is_supported"] else None,
    )
    fc_status = fact_check_res["verification_status"]
    evidence_items = (
        fact_check_res["contradicting_evidence"]
        + fact_check_res["supporting_evidence"]
        + fact_check_res["neutral_evidence"]
    )

    model_bundle = load_news_model()
    fake_prob: Optional[float] = None
    model_version = "fakenews-untrained-0.0"
    explanations = list(fact_check_res["explanations"])
    indicators: List[str] = []

    if model_bundle is not None:
        pipeline = model_bundle["pipeline"]
        vectorizer = pipeline.named_steps["tfidf"]
        classifier = pipeline.named_steps["clf"]
        model_version = model_bundle.get("version", "fakenews-tfidf-logreg-1.0")

        # Classes: 0 = reliable, 1 = misleading/fake
        proba = pipeline.predict_proba([cleaned])[0]
        fake_prob = float(proba[1])

        text_exp = explain_linear_text_model(
            text=cleaned,
            vectorizer=vectorizer,
            classifier=classifier,
            predict_proba_fn=lambda texts: pipeline.predict_proba(texts),
            class_names=["Likely reliable", "Potentially misleading"],
            positive_class_idx=1,
            output_lang=output_language,
            use_lime=True,
        )
        explanations.insert(0, text_exp)
        indicators.extend([fc.description for fc in text_exp.feature_contributions[:4]])
    else:
        explanations.insert(
            0,
            explain_signal_metrics(
                method="FeatureImportance",
                metrics=[],
                summary="Model not trained or unavailable. Please complete model training.",
                limitations="Run python -m ml.training.pipeline --target fake_news to train and evaluate the multilingual classifier.",
            ),
        )

    if fc_status == "Contradicted":
        classification = "Contradicted by available evidence"
    elif fc_status == "Supported" and (fake_prob is None or fake_prob < 0.6):
        classification = "Likely reliable"
    elif fake_prob is None:
        classification = "Insufficient evidence"
    elif fake_prob >= 0.58:
        classification = "Potentially misleading"
    elif fake_prob <= 0.35:
        classification = "Likely reliable"
    else:
        classification = "Insufficient evidence"

    if lang_info.get("unsupported_notice"):
        indicators.append(lang_info["unsupported_notice"])
    if extracted_urls:
        indicators.append(f"Contains {len(extracted_urls)} embedded URL(s); verify destination links separately.")

    risk = assess_unified_risk(
        module_type="fake_news",
        prediction_label=classification,
        calibrated_probability=fake_prob,
        output_language=output_language,
        fact_check_status=fc_status if fc_status != "Insufficient evidence" else None,
        key_signals=indicators or [f"Classification: {classification}"],
        recommendation_keys=["rec_verify_official", "rec_no_open_link", "rec_report_cyber"],
        module_signals={
            "classification": classification,
            "fake_probability": fake_prob,
            "fact_check_status": fc_status,
            "detected_language": lang_info["language"],
            "model_trained": model_bundle is not None,
        },
        model_trained=model_bundle is not None,
    )

    return {
        "detected_language": lang_info,
        "classification_label": classification,
        "model_probability": round(fake_prob, 4) if fake_prob is not None else None,
        "key_indicators": indicators,
        "extracted_urls": extracted_urls,
        "fact_check_status": fc_status,
        "evidence": evidence_items,
        "model_version": model_version,
        "risk_assessment": risk,
        "explanations": explanations,
    }
