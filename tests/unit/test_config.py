"""Ayarların varsayılan değerleri ve ortam değişkeniyle ezilmesi."""

import pytest

from src.config import Settings


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("DATABASE_URL", "MAX_UPLOAD_MB", "APP_ENV"):
        monkeypatch.delenv(key, raising=False)

    settings = Settings(_env_file=None)

    assert settings.max_upload_mb == 5
    assert settings.database_url.startswith("sqlite")
    assert settings.min_aligned_residues == 10
    assert settings.min_sequence_identity == 0.30


def test_environment_variable_overrides_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAX_UPLOAD_MB", "7")

    assert Settings(_env_file=None).max_upload_mb == 7
