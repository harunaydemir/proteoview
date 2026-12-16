"""Veri erişim fonksiyonları. Sadece veritabanı işi yapar; biyoinformatik mantığı içermez."""

import hashlib
from typing import TYPE_CHECKING

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.orm import Session

from src.models import Chain, Structure

if TYPE_CHECKING:
    from src.services.pdb_parser import ParsedStructure


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _owner_filter(session_id: str | None) -> ColumnElement[bool]:
    if session_id is None:
        return Structure.session_id.is_(None)
    return Structure.session_id == session_id


def _visible_filter(session_id: str | None) -> ColumnElement[bool]:
    """Bir oturumun görebildikleri: gömülü örnekler (NULL) + kendi yapıları."""
    if session_id is None:
        return Structure.session_id.is_(None)
    return or_(Structure.session_id.is_(None), Structure.session_id == session_id)


def create_structure(
    session: Session,
    *,
    parsed: "ParsedStructure",
    pdb_text: str,
    session_id: str | None,
    source: str,
    pdb_id: str | None,
    name: str,
) -> Structure:
    """Ayrıştırılmış yapıyı ve zincirlerini kaydeder."""
    structure = Structure(
        session_id=session_id,
        source=source,
        pdb_id=pdb_id,
        name=name[:200],
        title=parsed.title[:500],
        method=parsed.method[:100],
        resolution_angstrom=parsed.resolution,
        pdb_text=pdb_text,
        sha256=sha256_hex(pdb_text),
        n_chains=len(parsed.chains),
        n_residues=parsed.n_residues,
        n_atoms=parsed.n_atoms,
        chains=[
            Chain(chain_id=c.chain_id, n_residues=c.n_residues, sequence=c.sequence)
            for c in parsed.chains
        ],
    )
    session.add(structure)
    session.commit()
    return structure


def find_by_hash(session: Session, session_id: str | None, sha256: str) -> Structure | None:
    """Aynı oturumda aynı içeriğe sahip yapı var mı?"""
    query = select(Structure).where(_owner_filter(session_id), Structure.sha256 == sha256)
    return session.scalars(query).first()


def find_sample_by_pdb_id(session: Session, pdb_id: str) -> Structure | None:
    query = select(Structure).where(Structure.session_id.is_(None), Structure.pdb_id == pdb_id)
    return session.scalars(query).first()


def find_visible_by_pdb_id(
    session: Session, session_id: str | None, pdb_id: str
) -> Structure | None:
    """Oturumun görebildiği (örnek veya kendi) yapılar arasında bu PDB ID var mı?"""
    query = (
        select(Structure)
        .where(_visible_filter(session_id), Structure.pdb_id == pdb_id)
        .order_by(Structure.id)
    )
    return session.scalars(query).first()


def list_structures(session: Session, session_id: str | None) -> list[Structure]:
    query = select(Structure).where(_visible_filter(session_id)).order_by(Structure.id)
    return list(session.scalars(query))


def get_visible_structure(
    session: Session, structure_id: int, session_id: str | None
) -> Structure | None:
    query = select(Structure).where(Structure.id == structure_id, _visible_filter(session_id))
    return session.scalars(query).first()


def delete_structure(session: Session, structure: Structure) -> None:
    session.delete(structure)
    session.commit()
