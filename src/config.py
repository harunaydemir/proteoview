"""Uygulama yapılandırma ayarları."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Ortam değişkenlerinden okunan uygulama ayarları."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = "sqlite:///./proteoview.db"
    max_upload_mb: int = 5
    rcsb_base_url: str = "https://files.rcsb.org/download"
    rcsb_timeout_seconds: float = 10.0
    log_level: str = "INFO"
    session_cookie_name: str = "proteoview_session"


@lru_cache
def get_settings() -> Settings:
    """Önbelleğe alınmış yapılandırma nesnesini döndürür."""
    return Settings()
