# Model Artifact Storage Strategy (Local & Render Production)

- Trained lightweight `.joblib` models (`fake_news_model.joblib`, `url_phishing_model.joblib`, `studentshield_model.joblib`) live in `backend/models/artifacts/` and are tracked in Git so Render receives them automatically on deploy.
- Larger or runtime-retrained models (`deepfake_audio_model.joblib`, `deepfake_media_model.joblib`) should be placed on a **Render Persistent Disk** (set `MODEL_STORAGE_DIR=/var/data/models`) or hosted in object storage (set `MODEL_DOWNLOAD_MANIFEST_URL` pointing to a JSON map `{ "deepfake_audio_model.joblib": "https://..." }`).
- `ml/inference/loader.py` checks `MODEL_STORAGE_DIR`, `MODELS_DIR`, and `MODEL_DOWNLOAD_MANIFEST_URL` cleanly without writing datasets into MySQL.
