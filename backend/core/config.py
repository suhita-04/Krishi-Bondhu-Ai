"""
Central configuration.

Every secret (NASA API key, session signing key) is read from environment
variables. For local development they are loaded from a `.env` file in the
project root, which is listed in `.gitignore` and therefore never pushed to
GitHub. Copy `.env.example` to `.env` and fill in your own values.
"""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
MODELS_DIR = BACKEND_DIR / "models"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

try:  # python-dotenv is optional at runtime (Render/Docker inject real env vars)
    from dotenv import load_dotenv

    load_dotenv(PROJECT_ROOT / ".env", override=False)
except ImportError:  # pragma: no cover
    pass

log = logging.getLogger("krishi.config")


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _list(name: str, default: str = "") -> List[str]:
    raw = os.getenv(name, default)
    return [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]


@dataclass
class Settings:
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development").lower())

    # --- Secrets (never hard-code these) ---
    nasa_api_key: str = field(default_factory=lambda: os.getenv("NASA_API_KEY", "").strip())
    jwt_secret: str = field(default_factory=lambda: os.getenv("JWT_SECRET", "").strip())

    # --- Auth / sessions ---
    session_cookie_name: str = "kb_session"
    session_days: int = field(default_factory=lambda: int(os.getenv("SESSION_DAYS", "30")))
    cookie_secure: bool = field(default_factory=lambda: _bool("COOKIE_SECURE", False))

    # --- Storage ---
    database_path: Path = field(
        default_factory=lambda: Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "app.db")))
    )
    nasa_cache_dir: Path = field(
        default_factory=lambda: Path(os.getenv("NASA_CACHE_DIR", str(DATA_DIR / "nasa_power_cache")))
    )

    # --- NASA data access ---
    nasa_live_fetch: bool = field(default_factory=lambda: _bool("NASA_LIVE_FETCH", True))
    nasa_timeout_s: float = field(default_factory=lambda: float(os.getenv("NASA_TIMEOUT_S", "12")))

    # --- HTTP ---
    cors_origins: List[str] = field(default_factory=lambda: _list("CORS_ORIGINS"))

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


def _build_settings() -> Settings:
    s = Settings()
    if not s.jwt_secret:
        if s.is_production:
            raise RuntimeError(
                "JWT_SECRET is not set. Set it as an environment variable in production "
                "(e.g. Render dashboard → Environment)."
            )
        # Development fallback: random per-process key (users must log in again after restart).
        object.__setattr__(s, "jwt_secret", secrets.token_urlsafe(48))
        log.warning("JWT_SECRET not set – using a temporary random key (development only).")
    if len(s.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 characters long.")
    if not s.nasa_api_key:
        log.info("NASA_API_KEY not set – api.nasa.gov imagery will be disabled. "
                 "NASA POWER and GIBS do not need a key.")
    return s


settings = _build_settings()
