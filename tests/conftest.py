"""Ortak test fixture'ları."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.db import Database
from src.main import create_app


@pytest.fixture
def session() -> Iterator[Session]:
    """Her test için temiz, bellek içi (in-memory) bir veritabanı oturumu."""
    database = Database("sqlite://")
    database.create_tables()
    with database.session_factory() as db_session:
        yield db_session
    database.dispose()


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Açılış olaylarını (tablo oluşturma, tohumlama) çalıştıran, bellek içi DB'li istemci."""
    with TestClient(create_app("sqlite://")) as test_client:
        yield test_client
