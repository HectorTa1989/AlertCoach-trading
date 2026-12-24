from functools import lru_cache

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AlertCoach API"
    environment: str = "development"
    api_base_url: str = "http://localhost:8000"
    database_url: str = "postgresql+asyncpg://alertcoach:alertcoach@postgres:5432/alertcoach"
    redis_url: str = "redis://redis:6379/0"

    jwt_secret: SecretStr = SecretStr("change-me-in-production")
    jwt_algorithm: str = "HS256"
    jwt_expiry_minutes: int = 60 * 24 * 30
    google_client_ids: list[str] = Field(default_factory=list)
    apple_client_ids: list[str] = Field(default_factory=list)

    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-1.5-flash"

    firebase_credentials_json: str | None = None
    apns_key_id: str | None = None
    apns_team_id: str | None = None
    apns_bundle_id: str = "app.alertcoach.mobile"
    apns_key_path: str | None = None
    apns_use_sandbox: bool = True

    revenuecat_webhook_secret: SecretStr | None = None
    revenuecat_entitlement_id: str = "alertcoach_pro"
    sentry_dsn: str | None = None
    cors_origins: list[str] = Field(default_factory=list)
    webhook_rate_limit_per_minute: int = 60

    @model_validator(mode="after")
    def validate_production(self) -> "Settings":
        if not self.is_production:
            return self
        failures: list[str] = []
        if self.jwt_secret.get_secret_value() in {
            "",
            "change-me-in-production",
            "replace-with-a-long-random-value",
        }:
            failures.append("JWT_SECRET must be set to a unique random value")
        if len(self.jwt_secret.get_secret_value()) < 32:
            failures.append("JWT_SECRET must contain at least 32 characters")
        if not self.api_base_url.lower().startswith("https://"):
            failures.append("API_BASE_URL must use HTTPS")
        if self.apns_use_sandbox:
            failures.append("APNS_USE_SANDBOX must be false")
        if not self.google_client_ids and not self.apple_client_ids:
            failures.append("at least one OAuth client ID must be configured")
        if failures:
            raise ValueError("Invalid production configuration: " + "; ".join(failures))
        return self

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()

