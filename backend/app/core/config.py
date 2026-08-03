from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    app_name: str = "EdCoach+ API"
    environment: str = "dev"

    database_url: str = "postgresql+psycopg://edcoach:edcoach@127.0.0.1:5432/edcoach"
    redis_url: str = "redis://127.0.0.1:6379/0"

    jwt_secret_key: str = "dev-only-change-me"
    jwt_access_token_minutes: int = 60
    jwt_refresh_token_days: int = 7

    whatsapp_webhook_verify_token: str = "dev-verify-token"
    whatsapp_signature_header: str = "X-Hub-Signature-256"
    whatsapp_app_secret: str = "dev-app-secret"

    scheduler_batch_size_per_minute: int = 50
    scheduler_stagger_window_minutes: int = 120


settings = Settings()

