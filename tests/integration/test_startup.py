"""Uygulama açılışında tabloların oluşması ve örneklerin tohumlanması."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from src.main import create_app
from src.models import Structure


def test_startup_creates_tables_and_seeds_samples() -> None:
    app = create_app("sqlite://")

    with TestClient(app) as client:
        with app.state.db.session_factory() as session:
            count = session.scalar(select(func.count()).select_from(Structure))

        assert count == 1
        assert client.get("/health").status_code == 200


def test_seed_failure_does_not_stop_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_seed(session: object) -> int:
        raise RuntimeError("tohumlama hatası")

    monkeypatch.setattr("src.main.seed_samples", broken_seed)

    with TestClient(create_app("sqlite://")) as client:
        assert client.get("/health").status_code == 200
