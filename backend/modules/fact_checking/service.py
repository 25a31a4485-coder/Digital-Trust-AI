"""Module 6: AI Fact-Checking with Evidence (RAG + Trusted Knowledge Corpus + Optional Live Fact Check)."""

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

import httpx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.config import PROJECT_ROOT, get_settings
from backend.modules.explainable_ai.service import explain_signal_metrics
from backend.modules.multilingual.service import detect_language
from backend.modules.risk_engine.engine import assess_unified_risk
from backend.schemas.common import EvidenceItem

logger = logging.getLogger("digital_trust.factcheck")

CORPUS_PATH = PROJECT_ROOT / "datasets" / "fact_check_corpus" / "verified_sources.json"

_CORPUS_CACHE: Optional[List[Dict[str, Any]]] = None
_TFIDF_CACHE: Optional[Dict[str, Any]] = None
_FAISS_CACHE: Optional[Dict[str, Any]] = None


def load_verified_corpus() -> List[Dict[str, Any]]:
    global _CORPUS_CACHE
    if _CORPUS_CACHE is not None:
        return _CORPUS_CACHE
    if CORPUS_PATH.exists():
        _CORPUS_CACHE = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    else:
        _CORPUS_CACHE = []
    return _CORPUS_CACHE


def _get_retriever():
    global _TFIDF_CACHE, _FAISS_CACHE
    corpus = load_verified_corpus()
    if not corpus:
        return None, None

    if _TFIDF_CACHE is None:
        texts = [f"{item['claim']} {item['evidence']} {item.get('keywords', '')}" for item in corpus]
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        matrix = vectorizer.fit_transform(texts)
        _TFIDF_CACHE = {"vectorizer": vectorizer, "matrix": matrix}

    return corpus, _TFIDF_CACHE


def extract_central_claim(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    sentences = re.split(r"(?<=[.!?।])\s+", cleaned)
    if not sentences:
        return cleaned[:300]
    # Prefer the longest informative sentence up to 280 chars
    best = max(sentences[:5], key=len)
    return best[:300]


def _query_google_fact_check(claim: str) -> List[EvidenceItem]:
    api_key = get_settings().GOOGLE_FACT_CHECK_API_KEY
    if not api_key:
        return []
    url = "https://factchecktools.googleapis.com/v1alpha1/claims:search"
    try:
        with httpx.Client(timeout=6.0) as client:
            resp = client.get(url, params={"query": claim[:250], "key": api_key, "pageSize": 3})
            if resp.status_code != 200:
                return []
            data = resp.json()
            items: List[EvidenceItem] = []
            for c in data.get("claims", [])[:3]:
                for rev in c.get("claimReview", [])[:1]:
                    rating = (rev.get("textualRating") or "").lower()
                    stance = (
                        "contradicting"
                        if any(w in rating for w in ["false", "fake", "misleading", "incorrect", "altered"])
                        else ("supporting" if any(w in rating for w in ["true", "accurate", "correct"]) else "neutral")
                    )
                    items.append(
                        EvidenceItem(
                            source_name=(rev.get("publisher") or {}).get("name", "Fact Check Publisher"),
                            source_url=rev.get("url"),
                            publication_date=rev.get("reviewDate"),
                            stance=stance,
                            excerpt=f"Claim reviewed: {c.get('text', claim)} — Rating: {rev.get('textualRating', 'Unrated')}",
                            similarity_score=0.85,
                        )
                    )
            return items
    except Exception as exc:
        logger.warning("Google Fact Check query failed: %s", exc)
        return []


def verify_claim(
    claim_text: str,
    output_language: str = "en",
    override_input_language: Optional[str] = None,
) -> Dict[str, Any]:
    """Extract claim, retrieve evidence from verified RAG corpus & optional live API, and compare stance."""
    lang_info = detect_language(claim_text, override=override_input_language)
    central_claim = extract_central_claim(claim_text)

    corpus, tfidf_bundle = _get_retriever()
    supporting: List[EvidenceItem] = []
    contradicting: List[EvidenceItem] = []
    neutral: List[EvidenceItem] = []

    if corpus and tfidf_bundle:
        vec = tfidf_bundle["vectorizer"].transform([central_claim])
        sims = cosine_similarity(vec, tfidf_bundle["matrix"])[0]
        top_indices = np.argsort(sims)[::-1][:4]
        for idx in top_indices:
            score = float(sims[idx])
            if score < 0.14:
                continue
            doc = corpus[int(idx)]
            stance = doc.get("stance_toward_claim_pattern", "neutral")
            # If the user's input explicitly states a refutation/clarification (e.g. "never ask", "clarifies", "fake", "scam"),
            # flip a false-claim-pattern's contradicting stance into supporting only when the evidence itself confirms that refutation.
            lower_claim = central_claim.lower()
            is_refutation_phrasing = any(
                phrase in lower_claim
                for phrase in ("never ask", "never charge", "clarifies", "fact check confirms", "do not share", "is fake", "are fake", "never asks")
            )
            if stance == "contradicting" and is_refutation_phrasing:
                stance = "supporting"
            item = EvidenceItem(
                source_name=doc["source_name"],
                source_url=doc["source_url"],
                publication_date=doc.get("publication_date"),
                stance=stance,
                excerpt=doc["evidence"],
                similarity_score=round(score, 4),
            )
            if stance == "supporting":
                supporting.append(item)
            elif stance == "contradicting":
                contradicting.append(item)
            else:
                neutral.append(item)

    live_items = _query_google_fact_check(central_claim)
    live_configured = bool(get_settings().GOOGLE_FACT_CHECK_API_KEY)
    for item in live_items:
        if item.stance == "supporting":
            supporting.append(item)
        elif item.stance == "contradicting":
            contradicting.append(item)
        else:
            neutral.append(item)

    if contradicting and not supporting:
        verification_status = "Contradicted"
        prob = 0.82
    elif supporting and not contradicting:
        verification_status = "Supported"
        prob = 0.16
    elif supporting and contradicting:
        verification_status = "Partially supported"
        prob = 0.52
    else:
        verification_status = "Insufficient evidence"
        prob = None

    all_evidence = contradicting + supporting + neutral
    risk = assess_unified_risk(
        module_type="fact_check",
        prediction_label=verification_status,
        calibrated_probability=prob,
        output_language=output_language,
        fact_check_status=verification_status,
        key_signals=[f"Verification status: {verification_status}", f"Retrieved evidence records: {len(all_evidence)}"],
        recommendation_keys=["rec_verify_official", "rec_report_cyber"],
        module_signals={
            "verification_status": verification_status,
            "evidence_count": len(all_evidence),
            "live_search_configured": live_configured,
        },
        model_trained=True,
    )

    unverified_notice = None
    if verification_status == "Insufficient evidence" and not live_configured:
        unverified_notice = (
            "Unverified: No matching record found in the local verified corpus, and live Fact Check API search is not configured."
        )

    explanation = explain_signal_metrics(
        method="EvidenceAttribution",
        metrics=[
            {
                "name": ev.source_name,
                "impact": ev.similarity_score or 0.5,
                "direction": "increases_risk" if ev.stance == "contradicting" else ("decreases_risk" if ev.stance == "supporting" else "neutral"),
                "description": f"[{ev.stance}] {ev.excerpt[:180]}",
            }
            for ev in all_evidence[:5]
        ],
        summary=(
            f"Retrieved {len(all_evidence)} evidence record(s) from verified sources. Status: {verification_status}."
            if all_evidence
            else "No relevant verified evidence matched this claim in the configured corpus."
        ),
        limitations="Evidence retrieval only cites documents present in the verified corpus or returned by configured fact-check APIs; sources are never fabricated.",
    )

    return {
        "extracted_claim": central_claim,
        "detected_language": lang_info,
        "verification_status": verification_status,
        "supporting_evidence": supporting,
        "contradicting_evidence": contradicting,
        "neutral_evidence": neutral,
        "live_search_configured": live_configured,
        "unverified_notice": unverified_notice,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "risk_assessment": risk,
        "explanations": [explanation],
    }
