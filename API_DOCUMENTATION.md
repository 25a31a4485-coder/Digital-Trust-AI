# Digital Trust AI — API Documentation

Base URL: `http://127.0.0.1:8000` (proxied at `/api` from Vite dev server).

## System & Health
- `GET /api/health` — Application status, upload limits, and external API configuration flags.
- `GET /api/database/health` — Real MySQL connectivity and 18-table schema readiness check (`503` if disconnected).
- `GET /api/languages` — Supported languages (`en`, `te`, `hi`, `ta`, `kn`, `ml`).
- `GET /api/models/evaluations` — Held-out model evaluation report (`training/evaluation_report.json`).

## Authentication & Profile
- `POST /api/auth/register` — Register user (`full_name`, `email`, `password`, `preferred_language`).
- `POST /api/auth/login` — Authenticate and issue JWT backed by `user_sessions`.
- `POST /api/auth/logout` — Revoke active session token (`Bearer` required).
- `GET /api/auth/me` — Fetch authenticated user profile.
- `PATCH /api/auth/me` — Update `full_name` and `preferred_language`.

## AI Detection Modules
- `POST /api/news/analyze` — Fake news text analysis (`text`, `output_language`, `override_input_language`).
- `POST /api/news/analyze-file` — Multipart `.txt`/`.md`/`.csv` fake news analysis.
- `POST /api/audio/analyze` — Multipart `.wav`/`.mp3`/`.ogg`/`.flac`/`.m4a`/`.webm` deepfake audio analysis.
- `POST /api/links/analyze` — SSRF-safe URL phishing & threat-intel analysis (`url`, `output_language`).
- `POST /api/media/analyze` — Multipart image or video deepfake forensics (`file`, `media_kind`, `output_language`).
- `POST /api/qr/analyze` — Multipart QR image decoding, UPI parsing, and URL risk analysis.
- `POST /api/factcheck/verify` — Claim verification against verified RAG corpus and optional live Fact Check API.
- `POST /api/studentshield/analyze` — Student internship/job/scholarship/exam scam analysis.
- `POST /api/assistant/chat` — Multilingual RAG cybersecurity assistant.
- `GET /api/assistant/history/{session_key}` — Retrieve chat session messages.
- `DELETE /api/assistant/history/{session_key}` — Delete chat session history.

## Dashboard, History, Community & Admin
- `GET /api/dashboard/statistics` — Live MySQL counts, module breakdown, risk distribution, and recent activity.
- `GET /api/history` — Authenticated user's private scan history.
- `DELETE /api/history/{scan_id}` — Delete user's scan record and stored upload.
- `POST /api/feedback` — Submit scan accuracy feedback.
- `POST /api/community/submit` — Submit PII-masked community scam report (authenticated).
- `POST /api/community/submit-with-evidence` — Multipart report with screenshot evidence.
- `GET /api/community/reports` — Public PII-redacted community reports and category trends.
- `GET /api/admin/overview` — Admin/moderator report queue, counts, and `audit_logs` (`403` for standard users).
- `PATCH /api/admin/reports/{report_id}` — Update community report status (`Pending review`, `Under investigation`, `Confirmed`, `Rejected`, `Resolved`).
