# Digital Trust AI — Project Architecture

## High-Level System Design

1. **Presentation Layer (`frontend/`)**:
   - 20 responsive pages built with React 18 and Lucide icons (zero emojis).
   - `LanguageContext` switches the entire UI and passes `output_language` (`en`, `te`, `hi`, `ta`, `kn`, `ml`) to every backend request.
   - `VoiceInputButton` (`useVoiceInput.js`) integrates browser Web Speech API with permission, device-unavailable, and unsupported-engine fallbacks.

2. **API & Security Layer (`backend/main.py`, `backend/api/`, `backend/middleware/`, `backend/utils/security.py`)**:
   - FastAPI routers for Auth, Detection Modules, Community & Admin, Dashboard/History, and System Health.
   - Passwords hashed with `bcrypt`; JWT tokens backed by `user_sessions` revocation in MySQL.
   - SSRF protection (`validate_external_url`) blocks private, loopback, and link-local IP ranges and disables unsafe schemes.
   - File upload validator enforces extension allowlists, byte limits, and SHA-256 hashing inside `uploads/`.

3. **11 AI Detection & Protection Modules (`backend/modules/`)**:
   - **Module 1 (`fake_news`)**: Multilingual preprocessing, TF-IDF + LogisticRegression classifier, XAI token attribution, and evidence retrieval.
   - **Module 2 (`deepfake_audio`)**: Librosa 16kHz normalization, silence ratio, 20 MFCCs, spectral centroid/flatness/ZCR, waveform preview, and ASVspoof model loader (`Inconclusive` until trained).
   - **Module 3 (`scam_links`)**: 15 lexical/structural URL features, brand impersonation matching, local MySQL `threat_database`, optional Google Safe Browsing, Random Forest classifier + SHAP `TreeExplainer`.
   - **Module 4 (`explainable_ai`)**: SHAP linear/tree attribution, LIME local perturbation, acoustic & forensic signal attribution, and explicit limitation notices.
   - **Module 5 (`multilingual`)**: Unicode script detector for Telugu, Hindi, Tamil, Kannada, and Malayalam + `langdetect` + 6-language report/recommendation templates.
   - **Module 6 (`fact_checking`)**: Central claim extraction, TF-IDF / vector similarity retrieval over `datasets/fact_check_corpus/verified_sources.json`, and optional live Google Fact Check Tools API.
   - **Module 7 (`qr_scanner`)**: OpenCV + Pyzbar QR decoding, UPI payment URI inspection, and automatic URL routing to Module 3 without redirecting.
   - **Module 8 (`awareness_assistant`)**: Verified RAG cybersecurity chatbot (`datasets/awareness_kb/cyber_safety_kb.json`) with optional Gemini/OpenAI LLM and MySQL `chat_history` privacy deletion.
   - **Module 9 (`deepfake_media`)**: OpenCV Haar face detection, Laplacian variance, 2D FFT high-frequency ratio, color correlation, and bounded video frame sampling + temporal histogram consistency.
   - **Module 10 (`community_reports`)**: Authenticated scam reporting with automatic PII redaction (`redact_pii`), trend aggregation, and role-gated admin review.
   - **Module 11 (`studentshield`)**: Student-focused classifier for internships, jobs, scholarships, and exam phishing with context-aware payment checks and official recruitment domain verification.

4. **Unified Risk Analysis Engine (`backend/modules/risk_engine/engine.py`)**:
   - Synthesizes calibrated probabilities, SSRF overrides, threat intelligence matches, fact-check stances, and StudentShield payment/domain rules with a transparent `rule_trace`.

5. **Relational Database (`database/schema.sql`)**:
   - MySQL 8.0 (`digital_trust_db`) with 18 normalized tables (`users`, `user_sessions`, `scans`, `scan_results`, `news_analysis`, `audio_analysis`, `link_analysis`, `media_analysis`, `qr_analysis`, `fact_check_evidence`, `ai_explanations`, `community_reports`, `threat_database`, `student_scam_analysis`, `chat_history`, `user_feedback`, `admin_users`, `audit_logs`).
