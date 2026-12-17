"""SQLAlchemy modelleri (bkz. docs/02_ARCHITECTURE.md, ERD)."""

from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Tüm modellerin taban sınıfı."""


def utcnow() -> datetime:
    return datetime.now(UTC)


class Structure(Base):
    """Yüklenmiş bir protein yapısı. session_id NULL ise gömülü örnektir (salt-okunur)."""

    __tablename__ = "structures"
    __table_args__ = (UniqueConstraint("session_id", "sha256", name="uq_structure_session_sha"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str | None] = mapped_column(String(64), index=True)
    source: Mapped[str] = mapped_column(String(16))  # sample | rcsb | upload
    pdb_id: Mapped[str | None] = mapped_column(String(8))
    name: Mapped[str] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(String(500), default="")
    method: Mapped[str] = mapped_column(String(100), default="")
    resolution_angstrom: Mapped[float | None] = mapped_column(Float)
    pdb_text: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    n_chains: Mapped[int]
    n_residues: Mapped[int]
    n_atoms: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    chains: Mapped[list["Chain"]] = relationship(
        back_populates="structure",
        cascade="all, delete-orphan",
        order_by="Chain.id",
    )

    @property
    def read_only(self) -> bool:
        """Gömülü örnekler (oturumsuz) silinemez."""
        return self.session_id is None


class Chain(Base):
    """Bir yapıdaki protein zinciri ve dizisi (tek harfli)."""

    __tablename__ = "chains"
    __table_args__ = (
        UniqueConstraint("structure_id", "chain_id", name="uq_chain_structure_chain"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    structure_id: Mapped[int] = mapped_column(
        ForeignKey("structures.id", ondelete="CASCADE"), index=True
    )
    chain_id: Mapped[str] = mapped_column(String(8))
    n_residues: Mapped[int]
    sequence: Mapped[str] = mapped_column(Text)

    structure: Mapped["Structure"] = relationship(back_populates="chains")


class Comparison(Base):
    """İki yapının (seçili zincirler) sekans hizalamasına dayalı süperpozisyon sonucu."""

    __tablename__ = "comparisons"
    __table_args__ = (
        UniqueConstraint(
            "structure_a_id", "structure_b_id", "chain_a", "chain_b", name="uq_comparison_pair"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    structure_a_id: Mapped[int] = mapped_column(
        ForeignKey("structures.id", ondelete="CASCADE"), index=True
    )
    structure_b_id: Mapped[int] = mapped_column(
        ForeignKey("structures.id", ondelete="CASCADE"), index=True
    )
    chain_a: Mapped[str] = mapped_column(String(8))
    chain_b: Mapped[str] = mapped_column(String(8))
    aligned_residues: Mapped[int]
    sequence_identity: Mapped[float]
    rmsd_angstrom: Mapped[float]
    # Yapı B'yi A'ya hizalayan dönüşüm: x' = x · R + t (Biopython Superimposer sözleşmesi)
    rotation_json: Mapped[list[list[float]]] = mapped_column(JSON)
    translation_json: Mapped[list[float]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
