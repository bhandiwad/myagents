"""Centralised app config. Pulls from .env via pydantic-settings."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Model gateway
    anthropic_api_key: str = ""
    sify_gateway_provider: str = "anthropic"
    sify_gateway_model: str = "claude-sonnet-4-6"

    # Storage
    database_url: str = "sqlite+aiosqlite:///./data/sify.db"
    data_dir: Path = Path("./data")
    uploads_dir: Path = Path("./data/uploads")
    case_folders_dir: Path = Path("./data/case-folders")

    # Server
    app_env: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000"

    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.data_dir.mkdir(parents=True, exist_ok=True)
    s.uploads_dir.mkdir(parents=True, exist_ok=True)
    s.case_folders_dir.mkdir(parents=True, exist_ok=True)
    return s
