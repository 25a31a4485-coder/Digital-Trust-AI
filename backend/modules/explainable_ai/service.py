"""Module 4: Explainable AI — SHAP, LIME, Feature Importance, Text Highlighting, Acoustic & Forensic Attribution."""

import logging
import threading
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

from backend.modules.multilingual.service import translate_key
from backend.schemas.common import ExplanationBlock, FeatureContribution

logger = logging.getLogger("digital_trust.xai")
_EXPLAINER_LOCK = threading.Lock()
_TREE_EXPLAINER_CACHE: Dict[int, Any] = {}

XAI_LIMITATIONS_TEXT: Dict[str, str] = {
    "en": "Explanations reflect features weighted by the statistical/ML model on this input and are not standalone factual proof.",
    "te": "ఈ వివరణలు మోడల్ గుర్తించిన సంకేతాలపై ఆధారపడి ఉంటాయి; ఇవి స్వతంత్ర వాస్తవ నిరూపణ కాదు.",
    "hi": "ये स्पष्टीकरण मॉडल द्वारा मापे गए संकेतों पर आधारित हैं और स्वयं में अंतिम तथ्यात्मक प्रमाण नहीं हैं।",
    "ta": "இந்த விளக்கங்கள் மாதிரி எடைபோட்ட அம்சங்களை பிரதிபலிக்கின்றன; இவை தனிப்பட்ட உண்மைச் சான்று அல்ல.",
    "kn": "ಈ ವಿವರಣೆಗಳು ಮಾದರಿ ಅಳೆಯುವ ಲಕ್ಷಣಗಳನ್ನು ಆಧರಿಸಿವೆ; ಇವು ಸ್ವತಂತ್ರ ಸತ್ಯ ಪ್ರಮಾಣಪತ್ರವಲ್ಲ.",
    "ml": "ഈ വിശദീകരണങ്ങൾ മോഡൽ വിലയിരുത്തിയ സവിശേഷതകളെ അടിസ്ഥാനമാക്കിയുള്ളതാണ്; ഇവ സ്വതന്ത്ര തെളിവല്ല.",
}


def explain_linear_text_model(
    text: str,
    vectorizer: Any,
    classifier: Any,
    predict_proba_fn: Callable[[List[str]], np.ndarray],
    class_names: Sequence[str],
    positive_class_idx: int,
    output_lang: str = "en",
    use_lime: bool = True,
) -> ExplanationBlock:
    """Compute grounded token/n-gram contributions using SHAP (linear weights) and LIME."""
    contributions: List[FeatureContribution] = []
    highlighted: List[Dict[str, Any]] = []
    method_used = "FeatureImportance"

    # 1. Exact linear SHAP / TF-IDF coefficient attribution on present tokens
    try:
        vec = vectorizer.transform([text])
        feature_names = vectorizer.get_feature_names_out()
        if hasattr(classifier, "coef_"):
            coef = classifier.coef_
            row = coef[positive_class_idx] if coef.ndim > 1 and coef.shape[0] > 1 else coef[0]
            indices = vec.nonzero()[1]
            scored = []
            for idx in indices:
                weight = float(vec[0, idx] * row[idx])
                if abs(weight) > 1e-6:
                    scored.append((str(feature_names[idx]), weight))
            scored.sort(key=lambda x: abs(x[1]), reverse=True)
            for feat, val in scored[:8]:
                direction = "increases_risk" if val > 0 else "decreases_risk"
                contributions.append(
                    FeatureContribution(
                        feature=feat,
                        impact=round(abs(val), 4),
                        direction=direction,
                        description=(
                            f"Token '{feat}' pushed risk score upward ({val:+.4f})."
                            if val > 0
                            else f"Token '{feat}' pushed risk score downward ({val:+.4f})."
                        ),
                    )
                )
                highlighted.append({"segment": feat, "weight": round(val, 4), "direction": direction})
            method_used = "SHAP"
    except Exception as exc:
        logger.warning("Linear feature attribution skipped: %s", exc)

    # 2. Local model-agnostic LIME perturbation for short-to-medium texts
    if use_lime and len(text.split()) >= 4:
        try:
            from lime.lime_text import LimeTextExplainer

            explainer = LimeTextExplainer(class_names=list(class_names), random_state=42)
            exp = explainer.explain_instance(
                text[:2500],
                predict_proba_fn,
                labels=(positive_class_idx,),
                num_features=6,
                num_samples=120,
            )
            lime_items = exp.as_list(label=positive_class_idx)
            seen = {c.feature for c in contributions}
            for token, weight in lime_items:
                if token not in seen and abs(weight) > 1e-5:
                    direction = "increases_risk" if weight > 0 else "decreases_risk"
                    contributions.append(
                        FeatureContribution(
                            feature=token,
                            impact=round(abs(float(weight)), 4),
                            direction=direction,
                            description=f"LIME local perturbation weight for '{token}': {weight:+.4f}.",
                        )
                    )
                    highlighted.append({"segment": token, "weight": round(float(weight), 4), "direction": direction})
            if not contributions:
                method_used = "LIME"
        except Exception as exc:
            logger.debug("LIME explanation fallback skipped: %s", exc)

    summary_parts = [c.description for c in contributions[:4]]
    summary = (
        " ".join(summary_parts)
        if summary_parts
        else "No dominant lexical token exceeded the attribution threshold."
    )
    return ExplanationBlock(
        method=method_used,
        summary=summary,
        feature_contributions=contributions[:10],
        highlighted_segments=highlighted[:10],
        limitations=XAI_LIMITATIONS_TEXT.get(output_lang, XAI_LIMITATIONS_TEXT["en"]),
    )


def explain_tabular_tree_model(
    model: Any,
    feature_vector: np.ndarray,
    feature_names: Sequence[str],
    feature_descriptions: Dict[str, str],
    output_lang: str = "en",
) -> ExplanationBlock:
    """Compute SHAP TreeExplainer values (or exact feature importances fallback) for URL/tabular models."""
    contributions: List[FeatureContribution] = []
    method_used = "SHAP"

    try:
        model_key = id(model)
        explainer = _TREE_EXPLAINER_CACHE.get(model_key)
        if explainer is None:
            import shap

            with _EXPLAINER_LOCK:
                explainer = _TREE_EXPLAINER_CACHE.get(model_key)
                if explainer is None:
                    explainer = shap.TreeExplainer(model)
                    _TREE_EXPLAINER_CACHE[model_key] = explainer
        shap_vals = explainer.shap_values(feature_vector)
        if isinstance(shap_vals, list):
            vals = np.asarray(shap_vals[-1])[0]
        elif np.asarray(shap_vals).ndim == 3:
            vals = np.asarray(shap_vals)[0, :, -1]
        else:
            vals = np.asarray(shap_vals)[0]

        ranked = sorted(
            zip(feature_names, vals, feature_vector[0]),
            key=lambda item: abs(float(item[1])),
            reverse=True,
        )
        for name, sv, raw_val in ranked[:8]:
            sv_f = float(sv)
            direction = "increases_risk" if sv_f > 0.001 else ("decreases_risk" if sv_f < -0.001 else "neutral")
            human_desc = feature_descriptions.get(name, name)
            contributions.append(
                FeatureContribution(
                    feature=name,
                    impact=round(abs(sv_f), 4),
                    direction=direction,
                    description=f"{human_desc} (value={round(float(raw_val), 3)}, SHAP={sv_f:+.4f})",
                )
            )
    except Exception as exc:
        logger.warning("SHAP TreeExplainer fallback to model feature_importances_: %s", exc)
        method_used = "FeatureImportance"
        importances = getattr(model, "feature_importances_", None)
        if importances is not None:
            ranked = sorted(
                zip(feature_names, importances, feature_vector[0]),
                key=lambda item: float(item[1]),
                reverse=True,
            )
            for name, imp, raw_val in ranked[:8]:
                human_desc = feature_descriptions.get(name, name)
                contributions.append(
                    FeatureContribution(
                        feature=name,
                        impact=round(float(imp), 4),
                        direction="neutral",
                        description=f"{human_desc} (value={round(float(raw_val), 3)}, importance={float(imp):.4f})",
                    )
                )

    summary = " ".join(c.description for c in contributions[:4]) or translate_key("Insufficient evidence", output_lang)
    return ExplanationBlock(
        method=method_used,
        summary=summary,
        feature_contributions=contributions,
        highlighted_segments=[],
        limitations=XAI_LIMITATIONS_TEXT.get(output_lang, XAI_LIMITATIONS_TEXT["en"]),
    )


def explain_signal_metrics(
    method: str,
    metrics: List[Dict[str, Any]],
    summary: str,
    limitations: str,
) -> ExplanationBlock:
    """Build grounded explanations from measured acoustic, visual, or forensic signals."""
    contributions = [
        FeatureContribution(
            feature=m["name"],
            impact=round(float(m["impact"]), 4),
            direction=m.get("direction", "neutral"),
            description=m["description"],
        )
        for m in metrics
    ]
    return ExplanationBlock(
        method=method,
        summary=summary,
        feature_contributions=contributions,
        highlighted_segments=[],
        limitations=limitations,
    )
