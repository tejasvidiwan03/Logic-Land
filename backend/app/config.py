"""
Application configuration.

Reads settings from environment variables / a .env file using pydantic-settings.
A single cached `settings` instance is imported everywhere else in the app.

SECRET SAFETY: GEMINI_API_KEY, JWT_SECRET_KEY, and DATABASE_URL are treated as
secrets. They are only ever read from the environment (or a local .env file
that is gitignored) — never hardcoded, never logged, never returned in any
API response. `Settings.__repr__` is overridden below so accidentally
logging the settings object can't leak them either.
"""
import secrets
from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_SECRET_FIELD_NAMES = {"GEMINI_API_KEY", "JWT_SECRET_KEY"}
_INSECURE_DEFAULT_SECRET = "CHANGE_ME_super_secret_key_please_override_in_env"


class Settings(BaseSettings):
    # --- General ---
    APP_NAME: str = "LogicLand API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"          # development | staging | production
    DEBUG: bool = True

    # --- Database ---
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/logicland.db"

    # --- JWT / Auth ---
    JWT_SECRET_KEY: str = _INSECURE_DEFAULT_SECRET
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h

    # --- Google Gemini (NEVER exposed to the client; server-side only) ---
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"
    GEMINI_TIMEOUT_SECONDS: int = 45
    GEMINI_MAX_RETRIES: int = 3
    GEMINI_RETRY_BASE_DELAY: float = 1.5
    GEMINI_MAX_VALIDATION_RETRIES: int = 2  # attempts including the first one

    # --- CORS (comma separated, no wildcard in production) ---
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    # --- Trusted hosts / proxy (for TrustedHostMiddleware + X-Forwarded-* handling) ---
    ALLOWED_HOSTS: str = "*"  # comma-separated; set to real domain(s) in production
    TRUST_PROXY_HEADERS: bool = False  # set true behind ALB/CloudFront/nginx

    # --- Rate limiting ---
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_GENERATE: str = "10/minute"
    RATE_LIMIT_AUTH: str = "20/minute"

    # --- Logging ---
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "text"  # text | json  (use json in production for log aggregators)
    LOG_FILE: str = "logs/logicland.log"

    # --- Prompt limits ---
    MAX_PROMPT_LENGTH: int = 500
    MIN_PROMPT_LENGTH: int = 3

    # --- Error monitoring (optional; only activates if a DSN is provided) ---
    SENTRY_DSN: str = ""
    SENTRY_TRACES_SAMPLE_RATE: float = 0.1

    # --- Graceful shutdown ---
    GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS: int = 30

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ---- Derived helpers ----
    @property
    def cors_origins_list(self) -> list[str]:
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def allowed_hosts_list(self) -> list[str]:
        return [h.strip() for h in self.ALLOWED_HOSTS.split(",") if h.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() in ("production", "prod")

    # ---- Environment validation (fail fast rather than boot insecurely) ----
    @field_validator("ENVIRONMENT")
    @classmethod
    def _validate_environment(cls, v: str) -> str:
        allowed = {"development", "staging", "production"}
        if v.lower() not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}, got {v!r}")
        return v.lower()

    @model_validator(mode="after")
    def _validate_production_secrets(self) -> "Settings":
        if not self.is_production:
            return self

        problems: list[str] = []
        if not self.GEMINI_API_KEY:
            problems.append("GEMINI_API_KEY must be set (server-side only, never sent to clients).")
        if self.JWT_SECRET_KEY == _INSECURE_DEFAULT_SECRET or len(self.JWT_SECRET_KEY) < 32:
            problems.append(
                "JWT_SECRET_KEY must be overridden with a strong random value "
                "(>=32 chars) in production. Generate one with: "
                "python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        if self.DEBUG:
            problems.append("DEBUG must be false in production.")
        if self.CORS_ORIGINS.strip() == "*":
            problems.append("CORS_ORIGINS must not be '*' in production — list explicit origins.")
        if self.ALLOWED_HOSTS.strip() == "*":
            problems.append("ALLOWED_HOSTS should list explicit domain(s) in production.")

        if problems:
            raise ValueError(
                "Refusing to start with an insecure production configuration:\n- "
                + "\n- ".join(problems)
            )
        return self

    def __repr__(self) -> str:  # pragma: no cover - defensive redaction only
        redacted = {
            k: ("***REDACTED***" if k in _SECRET_FIELD_NAMES and v else v)
            for k, v in self.model_dump().items()
        }
        return f"Settings({redacted})"

    __str__ = __repr__


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()


def generate_secret() -> str:
    """Helper for docs/scripts: `python -c "from app.config import generate_secret; print(generate_secret())"`"""
    return secrets.token_hex(32)
