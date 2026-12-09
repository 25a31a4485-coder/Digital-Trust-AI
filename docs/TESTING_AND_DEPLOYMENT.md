# Testing, Dataset Acquisition, External APIs & Deployment Guide

## 1. External API Configuration (Optional)
All core modules operate locally without paid APIs. Optional API keys can be configured in `.env`:
- `LLM_PROVIDER` (`gemini` or `openai`) + `GEMINI_API_KEY` / `OPENAI_API_KEY`
- `GOOGLE_SAFE_BROWSING_API_KEY`
- `PHISHTANK_APP_KEY`
- `GOOGLE_FACT_CHECK_API_KEY`
- `STT_PROVIDER` / `STT_API_KEY`
- `TRANSLATION_PROVIDER` / `TRANSLATION_API_KEY`

Check `/api/health` or the **Settings** page in the UI to inspect live configuration status.

## 2. Dataset Sources & Limitations
- **Fake News**: UCSB LIAR (`train.tsv`, `valid.tsv`, `test.tsv`) + curated 6-language verified benchmark.
- **Scam Links**: OpenPhish public feed + Tranco Top-1M domains + curated official portals. Note: Tranco supplies root domains (`https://domain/`) while OpenPhish supplies full phishing paths, so held-out URL metrics should be interpreted with path-length distribution differences in mind.
- **StudentShield**: Curated 30-sample seed corpus (`datasets/student_scams/curated_seed_examples.csv`) transparently evaluated alongside the documented 6,000-sample collection target (`datasets/student_scams/README.md`).
- **Deepfake Audio & Media**: Require gated external downloads (ASVspoof 2019/2021, FaceForensics++, DFDC); until downloaded and trained, endpoints return real acoustic/forensic features and mark classification `Inconclusive`.

## 3. Production Deployment Notes
1. Build frontend: `cd frontend && npm run build` (outputs `frontend/dist/`).
2. Run backend behind a reverse proxy (Nginx/Caddy) with TLS (`HTTPS` is required by browsers for microphone and camera `getUserMedia` access in production).
3. Rotate `SECRET_KEY`, enforce strong MySQL user privileges, and schedule periodic cleanup of `uploads/` per `DATA_RETENTION_DAYS`.
