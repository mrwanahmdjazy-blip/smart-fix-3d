from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR / ".env", BACKEND_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SMART FIX 3D"
    env: str = "development"
    api_prefix: str = "/api/v1"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'smartfix.db').as_posix()}"
    frontend_url: str = "http://127.0.0.1:5173"
    jwt_secret: str = ""
    jwt_expire_minutes: int = 60 * 24 * 7
    # AES-256-GCM key material for sensitive database fields. Use a long random value in production.
    data_encryption_key: str = ""
    admin_email: str = "admin"
    admin_password: str = "1223334444"

    storage_dir: Path = BACKEND_DIR / "storage"
    static_dir: Path = BACKEND_DIR / "static"

    # AI provider (Google Gemini API: vision + structured JSON output)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    # Comma-separated fallback order if the configured model is missing or retired.
    gemini_fallback_models: str = "gemini-flash-latest,gemini-3.5-flash,gemini-3-flash,gemini-2.5-flash,gemini-2.5-flash-lite,gemini-2.0-flash"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    ai_timeout_seconds: float = 90.0

    max_images_per_diagnostic: int = 4
    max_image_bytes: int = 5 * 1024 * 1024

    @property
    def ai_configured(self) -> bool:
        return bool(self.gemini_api_key.strip())

    @property
    def effective_jwt_secret(self) -> str:
        if self.jwt_secret:
            return self.jwt_secret
        if not getattr(self, "_ephemeral_secret", None):
            self._ephemeral_secret = secrets.token_urlsafe(48)
        return self._ephemeral_secret


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    settings.static_dir.mkdir(parents=True, exist_ok=True)
    return settings
