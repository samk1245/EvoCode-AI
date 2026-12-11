"""Application configuration and environment settings."""
import logging
import os
import secrets
import tempfile
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


def _resolve_secret_key() -> str:
    """Resolve JWT signing key from environment or persist a local dev secret in temp storage."""
    env_secret = os.getenv("SECRET_KEY") or os.getenv("EVOCODE_SECRET_KEY")
    if env_secret:
        return env_secret
    key_file = Path(tempfile.gettempdir()) / "evocode_ai_dev_jwt.key"
    try:
        if key_file.exists():
            stored = key_file.read_text(encoding="utf-8").strip()
            if len(stored) >= 32:
                return stored
        generated = secrets.token_urlsafe(48)
        key_file.write_text(generated, encoding="utf-8")
        return generated
    except OSError:
        return secrets.token_urlsafe(48)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

    PROJECT_NAME: str = "EvoCode AI"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"

    # Security & Authentication
    SECRET_KEY: str = _resolve_secret_key()
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    ALGORITHM: str = "HS256"

    # CORS (Explicit local dev origins by default; override via BACKEND_CORS_ORIGINS)
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # Rate Limiting (per-minute sliding window per client IP & bucket)
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 180
    RATE_LIMIT_AUTH_PER_MINUTE: int = 40
    RATE_LIMIT_AI_PER_MINUTE: int = 45
    RATE_LIMIT_EXECUTION_PER_MINUTE: int = 45

    # Database: SQLite by default for zero-friction local run, PostgreSQL compatible
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./evocode.db")

    # Execution limits
    SANDBOX_TIMEOUT_SECONDS: float = 4.0
    SANDBOX_MAX_OUTPUT_CHARS: int = 32_768
    MAX_CODE_SIZE_BYTES: int = 100_000

    # AI Provider Configuration (keys always stay on backend via env vars)
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "deterministic")  # gemini | openai | anthropic | ollama | deterministic
    AI_API_KEY: str = os.getenv("AI_API_KEY", "")
    AI_MODEL: str = os.getenv("AI_MODEL", "")
    AI_BASE_URL: str = os.getenv("AI_BASE_URL", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")

    def resolve_ai_credentials(self) -> tuple[str, str, str, str]:
        """Return (provider, api_key, model, base_url) normalizing provider env fallbacks."""
        provider = (self.AI_PROVIDER or "deterministic").strip().lower()
        api_key = self.AI_API_KEY.strip()
        model = self.AI_MODEL.strip()
        base_url = self.AI_BASE_URL.strip()

        if provider in ("deterministic", "auto", ""):
            if self.GEMINI_API_KEY.strip():
                provider = "gemini"
                api_key = self.GEMINI_API_KEY.strip()
            elif self.OPENAI_API_KEY.strip():
                provider = "openai"
                api_key = self.OPENAI_API_KEY.strip()
            elif self.ANTHROPIC_API_KEY.strip():
                provider = "anthropic"
                api_key = self.ANTHROPIC_API_KEY.strip()
            elif api_key:
                provider = "openai"

        if provider == "gemini":
            api_key = api_key or self.GEMINI_API_KEY.strip()
            model = model or "gemini-2.5-flash"
            base_url = base_url or "https://generativelanguage.googleapis.com/v1beta"
        elif provider == "openai":
            api_key = api_key or self.OPENAI_API_KEY.strip()
            model = model or "gpt-4o-mini"
            base_url = base_url or "https://api.openai.com/v1"
        elif provider == "anthropic":
            api_key = api_key or self.ANTHROPIC_API_KEY.strip()
            model = model or "claude-3-5-sonnet-latest"
            base_url = base_url or "https://api.anthropic.com/v1"
        elif provider == "ollama":
            model = model or "qwen2.5-coder:7b"
            base_url = base_url or "http://localhost:11434"
        else:
            provider = "deterministic"

        return provider, api_key, model, base_url


settings = Settings()
