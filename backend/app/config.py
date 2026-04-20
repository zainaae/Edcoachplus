from __future__ import annotations

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="EDCOACH_", extra="ignore")

    environment: str = "dev"
    api_base_url: str = "http://localhost:8001"
    app_name: str = "EdCoach+ API"
    app_version: str = "0.2.0"
    debug: bool = True

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/edcoach"
    redis_url: str = "redis://localhost:6380/0"

    jwt_secret: SecretStr = SecretStr("dev-only-change-me")
    jwt_access_token_exp_minutes: int = 15
    jwt_refresh_token_exp_days: int = 7
    jwt_algorithm: str = "HS256"

    password_reset_token_exp_minutes: int = 60

    cors_allow_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    cors_max_age_seconds: int = 600

    # WhatsApp BSP webhook verification (placeholder; implement provider-specific validation later)
    whatsapp_webhook_shared_secret: str | None = None

    # Media defaults (Phase 1)
    max_whatsapp_video_mb: int = 15
    default_language: str = "en"

    # HTTP + request hardening
    trusted_hosts: list[str] = ["localhost", "127.0.0.1", "testserver"]
    body_size_limit_bytes: int = 1_048_576  # 1MB

    # Basic in-app limiter (use redis-backed limiter in distributed setups)
    auth_rate_limit_attempts: int = 10
    auth_rate_limit_window_seconds: int = 900
    api_rate_limit_requests: int = 120
    api_rate_limit_window_seconds: int = 60

    # Database query timeout in milliseconds
    db_statement_timeout_ms: int = 10_000

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        if self.environment in {"prod", "production"}:
            if self.debug:
                raise ValueError("Debug mode must be disabled in production.")
            if len(self.jwt_secret.get_secret_value()) < 32:
                raise ValueError("JWT secret must be at least 32 characters in production.")
        if self.jwt_access_token_exp_minutes > 15:
            raise ValueError("Access token TTL must be 15 minutes or less.")
        if self.jwt_refresh_token_exp_days > 7:
            raise ValueError("Refresh token TTL must be 7 days or less.")
        return self


settings = Settings()
