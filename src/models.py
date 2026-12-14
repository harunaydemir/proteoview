"""SQLAlchemy 2.x veritabani tablo modelleri."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    """Saat dilimi bilinciyle UTC zaman damgasi dondurur."""
    return datetime.now(UTC)


class Base(DeclarativeBase):
    """Tum SQLAlchemy modellerinin temel sinifi."""


class Structure(Base):
    """Protein 3B yapi kaydi (gomulu ornek, RCSB veya kullanici yuklemesi)."""

    __tablename__ = "structures"
    __table_args__ = (
        UniqueConstraint("session_id", "sha256", name="uq_structures_session_sha256"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    pdb_id: Mapped[str | None] = mapped_column(String(8), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    method: Mapped[str | None] = mapped_column(String(128), nullable=True)
    resolution_angstrom: Mapped[float | None] = mapped_column(Float, nullable=True)
    pdb_text: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    n_chains: Mapped[int] = mapped_column(Integer, nullable=False)
    n_residues: Mapped[int] = mapped_column(Integer, nullable=False)
    n_atoms: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    chains: Mapped[list[Chain]] = relationship(
        "Chain",
        back_populates="structure",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    analyses: Mapped[list[Analysis]] = relationship(
        "Analysis",
        back_populates="structure",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Chain(Base):
    """Bir yapiya ait polipeptit zinciri ozeti."""

    __tablename__ = "chains"
    __table_args__ = (
        UniqueConstraint("structure_id", "chain_id", name="uq_chains_structure_chain"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    structure_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("structures.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chain_id: Mapped[str] = mapped_column(String(8), nullable=False)
    n_residues: Mapped[int] = mapped_column(Integer, nullable=False)
    sequence: Mapped[str] = mapped_column(Text, nullable=False)

    structure: Mapped[Structure] = relationship("Structure", back_populates="chains")


class Analysis(Base):
    """Onbellege alinmis yapi analiz sonuclari (Ramachandran, temas haritasi, SASA)."""

    __tablename__ = "analyses"
    __table_args__ = (
        UniqueConstraint(
            "structure_id", "kind", "params_hash", name="uq_analyses_structure_kind_params"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    structure_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("structures.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    params_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    params_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    result_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    structure: Mapped[Structure] = relationship("Structure", back_populates="analyses")


class Comparison(Base):
    """Iki protein zinciri arasindaki Kabsch superpozisyon ve RMSD sonucu."""

    __tablename__ = "comparisons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    structure_a_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("structures.id", ondelete="CASCADE"), nullable=False, index=True
    )
    structure_b_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("structures.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chain_a: Mapped[str] = mapped_column(String(8), nullable=False)
    chain_b: Mapped[str] = mapped_column(String(8), nullable=False)
    aligned_residues: Mapped[int] = mapped_column(Integer, nullable=False)
    sequence_identity: Mapped[float] = mapped_column(Float, nullable=False)
    rmsd_angstrom: Mapped[float] = mapped_column(Float, nullable=False)
    rotation_json: Mapped[list] = mapped_column(JSON, nullable=False)
    translation_json: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
