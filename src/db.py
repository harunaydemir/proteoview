"""Veritabani baglantisi, oturum yonetimi ve gomulu ornek tohumlama."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from src.config import get_settings
from src.models import Base, Chain, Structure
from src.services.pdb_parser import parse_pdb_text

SAMPLE_1CRN_PATH = Path(__file__).resolve().parent / "data" / "samples" / "1CRN.pdb"


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
    """SQLite baglantilarinda yabanci anahtar (ON DELETE CASCADE) destegini acar."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    except Exception:
        pass
    finally:
        cursor.close()


def create_db_engine(database_url: str | None = None) -> Engine:
    """Verilen URL veya ayarlar uzerinden SQLAlchemy Engine olusturur."""
    url = database_url or get_settings().database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI bagimliligi icin veritabani oturumu saglar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_builtin_samples(db: Session) -> None:
    """Gomulu 1CRN ornegini veritabanina idempotent olarak ekler."""
    existing = db.scalar(
        select(Structure).where(
            Structure.source == "sample",
            Structure.pdb_id == "1CRN",
            Structure.session_id.is_(None),
        )
    )
    if existing is not None:
        return

    if not SAMPLE_1CRN_PATH.exists():
        return

    pdb_text = SAMPLE_1CRN_PATH.read_text(encoding="utf-8")
    parsed = parse_pdb_text(pdb_text, structure_id="1CRN")

    sample = Structure(
        session_id=None,
        source="sample",
        pdb_id="1CRN",
        name="1CRN (Crambin - Gomulu Ornek)",
        title=parsed.title,
        method=parsed.method,
        resolution_angstrom=parsed.resolution_angstrom,
        pdb_text=parsed.pdb_text,
        sha256=parsed.sha256,
        n_chains=parsed.n_chains,
        n_residues=parsed.n_residues,
        n_atoms=parsed.n_atoms,
    )
    for chain_info in parsed.chains:
        sample.chains.append(
            Chain(
                chain_id=chain_info.chain_id,
                n_residues=chain_info.n_residues,
                sequence=chain_info.sequence,
            )
        )

    db.add(sample)
    db.commit()


def init_db(target_engine: Engine | None = None) -> None:
    """Tablolari olusturur ve gomulu ornekleri tohumlar."""
    bind_engine = target_engine or engine
    Base.metadata.create_all(bind=bind_engine)
    session_factory = sessionmaker(
        bind=bind_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    with session_factory() as db:
        seed_builtin_samples(db)
