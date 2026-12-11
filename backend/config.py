"""Application configuration and external service status inspection."""

from functools import lru_cache
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
ROOT_ENV_FILE = PROJECT_ROOT / ".env"
BACKEND_ENV_FILE = BACKEND_DIR / ".env"


def load_project_dotenv() -> Path:
    """Load .env via python-dotenv when present locally without overriding host env vars."""
    if ROOT_ENV_FILE.exists():
        load_dotenv(dotenv_path=ROOT_ENV_FILE, override=False)
        return ROOT_ENV_FILE
    if BACKEND_ENV_FILE.exists():
        load_dotenv(dotenv_path=BACKEND_ENV_FILE, override=False)
        return BACKEND_ENV_FILE
    return ROOT_ENV_FILE


ACTIVE_ENV_FILE = load_project_dotenv()


class Settings(BaseSettings):
    """Typed application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_ENV_FILE), str(BACKEND_ENV_FILE)),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "Digital Trust AI"
    APP_ENV: str = "development"
    APP_DEBUG: bool = False
    SECRET_KEY: str = Field(default="dev-insecure-change-in-production-min-32-chars-key")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,https://25a31a4485-coder.github.io"

    # MySQL (mandatory primary DB — no silent SQLite/JSON fallback)
    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "digital_trust_user"
    MYSQL_PASSWORD: str = ""
    MYSQL_DATABASE: str = "digital_trust_db"
    MYSQL_POOL_SIZE: int = 5
    MYSQL_SSL_REQUIRED: bool = False
    MYSQL_SSL_CA: str = ""

    # Upload & resource limits
    UPLOAD_DIR: str = "uploads"
    MAX_TEXT_LENGTH: int = 20000
    MAX_AUDIO_SIZE_MB: int = 25
    MAX_IMAGE_SIZE_MB: int = 15
    MAX_VIDEO_SIZE_MB: int = 60
    VIDEO_MAX_SAMPLE_FRAMES: int = 24
    VIDEO_PROCESSING_TIMEOUT_SEC: int = 45
    DATA_RETENTION_DAYS: int = 30
    RATE_LIMIT_PER_MINUTE: int = 60

    # Optional external services
    LLM_PROVIDER: str = "none"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""

    STT_PROVIDER: str = "none"
    STT_API_KEY: str = ""

    TRANSLATION_PROVIDER: str = "none"
    TRANSLATION_API_KEY: str = ""

    GOOGLE_SAFE_BROWSING_API_KEY: str = ""
    PHISHTANK_APP_KEY: str = ""
    GOOGLE_FACT_CHECK_API_KEY: str = ""
    SERPER_API_KEY: str = ""

    # Model paths & Render persistent storage options
    MODELS_DIR: str = "backend/models/artifacts"
    MODEL_STORAGE_DIR: str = ""
    MODEL_DOWNLOAD_MANIFEST_URL: str = ""
    VECTOR_INDEX_DIR: str = "backend/models/vector_store"
    ENABLE_PRETRAINED_TRANSFORMERS: bool = True

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip().rstrip("/") for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        return p if p.is_absolute() else PROJECT_ROOT / p

    @property
    def models_path(self) -> Path:
        raw = self.MODEL_STORAGE_DIR.strip() or self.MODELS_DIR
        p = Path(raw)
        return p if p.is_absolute() else PROJECT_ROOT / p

    @property
    def vector_store_path(self) -> Path:
        p = Path(self.VECTOR_INDEX_DIR)
        return p if p.is_absolute() else PROJECT_ROOT / p

    def external_services_status(self) -> Dict[str, Dict[str, object]]:
        """Return clear configuration status for external APIs without exposing keys."""
        llm_configured = bool(
            (self.LLM_API_KEY or self.GEMINI_API_KEY or self.OPENAI_API_KEY)
            and self.LLM_PROVIDER.lower() != "none"
        )
        return {
            "llm_assistant": {
                "configured": llm_configured,
                "provider": self.LLM_PROVIDER if llm_configured else "local_rag_knowledge_base",
                "message": (
                    f"Configured ({self.LLM_PROVIDER})"
                    if llm_configured
                    else "External LLM API key not configured; using local verified RAG knowledge base."
                ),
            },
            "speech_to_text_fallback": {
                "configured": bool(self.STT_API_KEY and self.STT_PROVIDER.lower() != "none"),
                "provider": self.STT_PROVIDER if self.STT_API_KEY else "browser_web_speech_api",
                "message": (
                    f"Server STT configured ({self.STT_PROVIDER})"
                    if self.STT_API_KEY and self.STT_PROVIDER.lower() != "none"
                    else "Server STT API not configured; using browser Web Speech API with manual typing fallback."
                ),
            },
            "translation_api": {
                "configured": bool(self.TRANSLATION_API_KEY and self.TRANSLATION_PROVIDER.lower() != "none"),
                "provider": self.TRANSLATION_PROVIDER if self.TRANSLATION_API_KEY else "local_multilingual_dictionaries",
                "message": (
                    f"Configured ({self.TRANSLATION_PROVIDER})"
                    if self.TRANSLATION_API_KEY and self.TRANSLATION_PROVIDER.lower() != "none"
                    else "External translation API not configured; using curated 6-language UI/report dictionaries and multilingual embeddings."
                ),
            },
            "google_safe_browsing": {
                "configured": bool(self.GOOGLE_SAFE_BROWSING_API_KEY),
                "provider": "google_safe_browsing_v4" if self.GOOGLE_SAFE_BROWSING_API_KEY else "local_ml_and_threat_db",
                "message": (
                    "Configured"
                    if self.GOOGLE_SAFE_BROWSING_API_KEY
                    else "GOOGLE_SAFE_BROWSING_API_KEY not set; using trained URL ML model and local threat intelligence feeds."
                ),
            },
            "phishtank": {
                "configured": bool(self.PHISHTANK_APP_KEY),
                "provider": "phishtank" if self.PHISHTANK_APP_KEY else "local_threat_db",
                "message": (
                    "Configured"
                    if self.PHISHTANK_APP_KEY
                    else "PHISHTANK_APP_KEY not set; checking local threat_database table."
                ),
            },
            "fact_check_live_search": {
                "configured": bool(self.GOOGLE_FACT_CHECK_API_KEY or self.SERPER_API_KEY),
                "provider": (
                    "google_fact_check_tools"
                    if self.GOOGLE_FACT_CHECK_API_KEY
                    else ("serper" if self.SERPER_API_KEY else "local_verified_rag_corpus")
                ),
                "message": (
                    "Configured"
                    if (self.GOOGLE_FACT_CHECK_API_KEY or self.SERPER_API_KEY)
                    else "Live web fact-check API key not set; querying local verified FAISS knowledge corpus and flagging unknown claims as unverified."
                ),
            },
        }


    def mysql_config_diagnostics(self) -> Dict[str, object]:
        """Return safe MySQL configuration diagnostics without exposing MYSQL_PASSWORD."""
        env_exists = ROOT_ENV_FILE.exists() or BACKEND_ENV_FILE.exists()
        host_val = (self.MYSQL_HOST or "").strip()
        host_valid = bool(
            host_val
            and host_val.lower()
            not in {"cloud database host", "your-mysql-host", "replace-with-your-mysql-host"}
        )
        pwd_set = bool(self.MYSQL_PASSWORD and self.MYSQL_PASSWORD != "replace-with-your-mysql-password")
        return {
            "config_source": "dotenv_file" if env_exists else "environment_variables",
            "env_file_exists": env_exists,
            "env_file_path": str(ACTIVE_ENV_FILE),
            "mysql_host": self.MYSQL_HOST,
            "mysql_host_configured": host_valid,
            "mysql_port": self.MYSQL_PORT,
            "mysql_user": self.MYSQL_USER,
            "mysql_database": self.MYSQL_DATABASE,
            "mysql_password_configured": pwd_set,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_project_dotenv()
    return Settings()
