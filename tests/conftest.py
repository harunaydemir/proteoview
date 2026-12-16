"""Ortak test fixture'ları."""

from collections.abc import Iterator

import pytest
from sqlalchemy.orm import Session

from src.db import Database


@pytest.fixture
def session() -> Iterator[Session]:
    """Her test için temiz, bellek içi (in-memory) bir veritabanı oturumu."""
    database = Database("sqlite://")
    database.create_tables()
    with database.session_factory() as db_session:
        yield db_session
    database.dispose()
