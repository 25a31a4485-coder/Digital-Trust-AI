"""Module 8: AI Scam Awareness Assistant (6-Language RAG Cybersecurity Chatbot)."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

import httpx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.config import PROJECT_ROOT, get_settings
from backend.database import DatabaseUnavailableError, db
from backend.modules.multilingual.service import detect_language

logger = logging.getLogger("digital_trust.assistant")

KB_PATH = PROJECT_ROOT / "datasets" / "awareness_kb" / "cyber_safety_kb.json"
_KB_CACHE: Optional[List[Dict[str, Any]]] = None
_KB_TFIDF: Optional[Dict[str, Any]] = None

DISCLAIMER_BY_LANG: Dict[str, str] = {
    "en": "Note: I am an AI cybersecurity awareness assistant, not a police officer or government authority. For active financial fraud in India, call 1930 or report at https://cybercrime.gov.in.",
    "te": "గమనిక: నేను AI సైబర్ భద్రతా సహాయకుడిని మాత్రమే, పోలీసు లేదా ప్రభుత్వ అధికారిని కాదు. ఆర్థిక మోసం జరిగితే 1930 కు కాల్ చేయండి లేదా https://cybercrime.gov.in లో ఫిర్యాదు చేయండి.",
    "hi": "नोट: मैं एक AI साइबर सुरक्षा जागरूकता सहायक हूँ, पुलिस या सरकारी अधिकारी नहीं। सक्रिय वित्तीय धोखाधड़ी के लिए 1930 पर कॉल करें या https://cybercrime.gov.in पर रिपोर्ट करें।",
    "ta": "குறிப்பு: நான் ஒரு AI இணைய பாதுகாப்பு உதவியாளர் மட்டுமே, காவல்துறை அல்லது அரசு அதிகாரி அல்ல. நிதி மோசடிக்கு 1930 அழைக்கவும் அல்லது https://cybercrime.gov.in இல் புகார் செய்யவும்.",
    "kn": "ಸೂಚನೆ: ನಾನು AI ಸೈಬರ್ ಸುರಕ್ಷತಾ ಸಹಾಯಕ ಮಾತ್ರ, ಪೊಲೀಸ್ ಅಥವಾ ಸರ್ಕಾರಿ ಅಧಿಕಾರಿಯಲ್ಲ. ಸೈಬರ್ ವಂಚನೆಗೆ 1930 ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ https://cybercrime.gov.in ನಲ್ಲಿ ದೂರು ನೀಡಿ.",
    "ml": "കുറിപ്പ്: ഞാൻ ഒരു AI സൈബർ സുരക്ഷാ സഹായി മാത്രമാണ്, പോലീസ് അല്ലെങ്കിൽ സർക്കാർ ഉദ്യോഗസ്ഥനല്ല. സൈബർ തട്ടിപ്പിന് 1930-ൽ വിളിക്കുക അല്ലെങ്കിൽ https://cybercrime.gov.in-ൽ റിപ്പോർട്ട് ചെയ്യുക.",
}


def _load_kb():
    global _KB_CACHE, _KB_TFIDF
    if _KB_CACHE is None:
        _KB_CACHE = json.loads(KB_PATH.read_text(encoding="utf-8")) if KB_PATH.exists() else []
    if _KB_CACHE and _KB_TFIDF is None:
        docs = [f"{d['topic']} {d['question_patterns']} {d['guidance'].get('en', '')}" for d in _KB_CACHE]
        vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        mat = vec.fit_transform(docs)
        _KB_TFIDF = {"vectorizer": vec, "matrix": mat}
    return _KB_CACHE, _KB_TFIDF


def _retrieve_kb_docs(query: str, top_k: int = 3) -> List[Dict[str, Any]]:
    kb, bundle = _load_kb()
    if not kb or not bundle:
        return []
    q_vec = bundle["vectorizer"].transform([query])
    sims = cosine_similarity(q_vec, bundle["matrix"])[0]
    top_idx = np.argsort(sims)[::-1][:top_k]
    results = []
    for i in top_idx:
        if float(sims[i]) >= 0.08:
            doc = dict(kb[int(i)])
            doc["score"] = round(float(sims[i]), 4)
            results.append(doc)
    return results


def _call_optional_llm(prompt: str, context_docs: List[Dict[str, Any]], output_language: str) -> Optional[str]:
    settings = get_settings()
    provider = settings.LLM_PROVIDER.lower()
    if provider == "none":
        return None
    context_text = "\n\n".join(
        f"Topic: {d['topic']}\nGuidance: {d['guidance'].get('en', '')}\nOfficial Sources: {', '.join(s['url'] for s in d.get('sources', []))}"
        for d in context_docs
    )
    system_prompt = (
        f"You are Digital Trust AI Scam Awareness Assistant. Answer strictly using the verified context below in language code '{output_language}'. "
        "Never claim to be police or government authority. Never invent URLs."
    )
    try:
        if provider == "gemini" and (settings.GEMINI_API_KEY or settings.LLM_API_KEY):
            key = settings.GEMINI_API_KEY or settings.LLM_API_KEY
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.LLM_MODEL}:generateContent?key={key}"
            body = {
                "contents": [{"parts": [{"text": f"{system_prompt}\n\nVerified Context:\n{context_text}\n\nUser Question: {prompt}"}]}]
            }
            with httpx.Client(timeout=12.0) as client:
                r = client.post(url, json=body)
                if r.status_code == 200:
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        elif provider == "openai" and (settings.OPENAI_API_KEY or settings.LLM_API_KEY):
            key = settings.OPENAI_API_KEY or settings.LLM_API_KEY
            with httpx.Client(timeout=12.0) as client:
                r = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}"},
                    json={
                        "model": settings.LLM_MODEL or "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": f"Verified Context:\n{context_text}\n\nQuestion: {prompt}"},
                        ],
                    },
                )
                if r.status_code == 200:
                    return r.json()["choices"][0]["message"]["content"]
    except Exception as exc:
        logger.warning("Optional LLM call failed, falling back to verified RAG response: %s", exc)
    return None


def chat_with_assistant(
    message: str,
    output_language: str = "en",
    session_key: Optional[str] = None,
    user_id: Optional[int] = None,
    attachment: Optional[Dict[str, Any]] = None,
    photo_context_note: Optional[str] = None,
) -> Dict[str, Any]:
    """Answer user cybersecurity questions grounded in verified RAG KB and optional LLM."""
    sess = session_key or uuid.uuid4().hex
    clean_message = (message or "").strip()
    retrieval_query = clean_message or (
        "How do I identify a fake internship, phishing screenshot, or QR code scam?"
    )
    if photo_context_note:
        retrieval_query = f"{retrieval_query} {photo_context_note}".strip()
    lang_detected = detect_language(clean_message or retrieval_query)
    docs = _retrieve_kb_docs(retrieval_query, top_k=2)

    llm_reply = _call_optional_llm(retrieval_query, docs, output_language) if docs else None
    sources: List[Dict[str, str]] = []
    for d in docs:
        sources.extend(d.get("sources", []))

    if llm_reply:
        reply_text = llm_reply
        response_mode = "llm_rag"
    elif docs:
        primary = docs[0]
        guidance = primary["guidance"].get(output_language) or primary["guidance"].get("en", "")
        reply_text = guidance
        response_mode = "verified_rag_kb"
    else:
        fallback_kb, _ = _load_kb()
        general_doc = fallback_kb[0] if fallback_kb else None
        if general_doc:
            reply_text = general_doc["guidance"].get(output_language) or general_doc["guidance"].get("en", "")
            sources = general_doc.get("sources", [])
        else:
            reply_text = "Verify links, OTPs, and payment requests through official channels before acting."
        response_mode = "verified_rag_general"

    if photo_context_note:
        reply_text = f"{photo_context_note}\n\n{reply_text}"

    disclaimer = DISCLAIMER_BY_LANG.get(output_language, DISCLAIMER_BY_LANG["en"])
    full_reply = f"{reply_text}\n\n{disclaimer}"

    stored_user_msg = clean_message or (
        f"[Photo attached: {attachment.get('filename', 'image')}]" if attachment else ""
    )
    user_sources_payload: Any = (
        {"sources": [], "attachment": attachment} if attachment else []
    )

    try:
        db.execute(
            "INSERT INTO chat_history (user_id, session_key, role, language, message_text, sources_json) VALUES (%s, %s, 'user', %s, %s, %s)",
            (user_id, sess, output_language, stored_user_msg[:4000], json.dumps(user_sources_payload, ensure_ascii=False)),
        )
        db.execute(
            "INSERT INTO chat_history (user_id, session_key, role, language, message_text, sources_json) VALUES (%s, %s, 'assistant', %s, %s, %s)",
            (user_id, sess, output_language, full_reply, json.dumps(sources, ensure_ascii=False)),
        )
    except DatabaseUnavailableError:
        pass

    return {
        "session_key": sess,
        "detected_input_language": lang_detected,
        "output_language": output_language,
        "reply": full_reply,
        "sources": sources,
        "attachment": attachment,
        "response_mode": response_mode,
        "llm_configured": get_settings().external_services_status()["llm_assistant"]["configured"],
    }
