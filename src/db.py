"""Veritabanı bağlantısı ve oturum yönetimi."""

from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src.models import Base


def _enable_sqlite_foreign_keys(dbapi_connection: Any, connection_record: Any) -> None:
    """SQLite'ta yabancı anahtar kısıtlarını (ON DELETE CASCADE vb.) etkinleştirir."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


class Database:
    """Engine ve oturum fabrikasını tek yerde toplar. Oluşturmak bağlantı açmaz."""

    def __init__(self, database_url: str) -> None:
        url = make_url(database_url)
        is_sqlite = url.get_backend_name() == "sqlite"
        self.sqlite_path: Path | None = None
        engine_kwargs: dict[str, Any] = {}

        if is_sqlite:
            engine_kwargs["connect_args"] = {"check_same_thread": False}
            if url.database in (None, "", ":memory:"):
                # Bellek içi veritabanı: tüm thread'ler aynı bağlantıyı paylaşmalı (testler)
                engine_kwargs["poolclass"] = StaticPool
            else:
                self.sqlite_path = Path(url.database)

        self.engine: Engine = create_engine(url, **engine_kwargs)
        if is_sqlite:
            event.listen(self.engine, "connect", _enable_sqlite_foreign_keys)
        self.session_factory: sessionmaker[Session] = sessionmaker(
            bind=self.engine, expire_on_commit=False
        )

    def create_tables(self) -> None:
        """Tabloları oluşturur (yoksa). SQLite dosyasının klasörünü de açar."""
        if self.sqlite_path is not None:
            self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(self.engine)

    def dispose(self) -> None:
        self.engine.dispose()
