"""Uygulama ayarları: tüm yapılandırma ortam değişkenlerinden okunur."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Ortam değişkenleri (büyük/küçük harf duyarsız) ve isteğe bağlı .env dosyası."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./data/proteoview.db"
    max_upload_mb: int = 5
    rcsb_base_url: str = "https://files.rcsb.org/download"
    rcsb_timeout_seconds: float = 10.0
    session_cookie_name: str = "pv_session"
    min_aligned_residues: int = 10
    min_sequence_identity: float = 0.30


@lru_cache
def get_settings() -> Settings:
    """Ayarları bir kez okuyup önbelleğe alır."""
    return Settings()
