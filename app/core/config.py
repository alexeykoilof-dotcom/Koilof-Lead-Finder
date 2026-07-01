from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "local"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_secret_key: str = "change-me"
    database_url: str = "postgresql+psycopg://user:password@localhost:5432/koilof_leads"
    redis_url: str = "redis://localhost:6379/0"

    yandex_maps_api_key: str | None = None
    twogis_api_key: str | None = None

    openai_api_key: str | None = None
    llm_provider: str = "template"
    llm_model: str | None = None

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_from_name: str = "Koilof"
    outreach_review_email: str | None = None
    outreach_review_mode: bool = True

    telegram_bot_token: str | None = None

    daily_email_limit: int = Field(default=30, ge=0)
    send_delay_seconds: int = Field(default=120, ge=0)
    dry_run: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def is_local(self) -> bool:
        return self.app_env == "local"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
