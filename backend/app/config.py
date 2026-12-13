"""Centralized configuration for MathGenius AI backend."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

# Load .env from backend directory if present
BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)
else:
    load_dotenv()

_EPHEMERAL_AUTH_SECRET = secrets.token_urlsafe(32)


def _parse_origins(raw: str) -> list[str]:
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]


def _parse_int(raw: str | None, default: int) -> int:
    try:
        return int(raw) if raw is not None else default
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    app_name: str = "Reasoning Chatbot"
    app_version: str = "1.0.0"
    ai_provider: str = field(default_factory=lambda: os.getenv("AI_PROVIDER", "gemini").strip().lower())
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip())
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash")
    backend_host: str = field(default_factory=lambda: os.getenv("BACKEND_HOST", "127.0.0.1").strip())
    backend_port: int = field(default_factory=lambda: _parse_int(os.getenv("BACKEND_PORT"), 8000))
    allowed_origins: list[str] = field(
        default_factory=lambda: _parse_origins(
            os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        )
    )
    max_image_size_mb: int = field(default_factory=lambda: _parse_int(os.getenv("MAX_IMAGE_SIZE_MB"), 5))
    math_timeout_seconds: int = field(default_factory=lambda: _parse_int(os.getenv("MATH_TIMEOUT_SECONDS"), 8))
    rate_limit_rpm: int = field(default_factory=lambda: _parse_int(os.getenv("RATE_LIMIT_REQUESTS_PER_MINUTE"), 60))
    auth_secret_key: str = field(
        default_factory=lambda: os.getenv("AUTH_SECRET_KEY", "").strip() or _EPHEMERAL_AUTH_SECRET
    )
    auth_token_expire_hours: int = field(
        default_factory=lambda: _parse_int(os.getenv("AUTH_TOKEN_EXPIRE_HOURS"), 168)
    )
    auth_db_path: Path = field(default_factory=lambda: BACKEND_DIR / "data" / "mathgenius.db")

    @property
    def max_image_bytes(self) -> int:
        return self.max_image_size_mb * 1024 * 1024

    @property
    def is_ai_configured(self) -> bool:
        return self.ai_provider == "gemini" and bool(self.gemini_api_key)


def get_settings() -> Settings:
    """Return fresh settings instance reflecting current environment."""
    return Settings()
