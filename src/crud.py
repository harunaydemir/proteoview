"""Veritabani erisim (CRUD) fonksiyonlari."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from src.errors import (
    ComparisonNotFoundError,
    ReadOnlyStructureError,
    StructureNotFoundError,
)
from src.models import Analysis, Chain, Comparison, Structure
from src.services.pdb_parser import ParsedStructure


def compute_params_hash(params: dict[str, Any]) -> str:
    """Analiz parametreleri sozlugunden deterministik SHA-256 ozeti uretir."""
    serialized = json.dumps(params, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def create_or_get_structure(
    db: Session,
    *,
    session_id: str,
    source: str,
    name: str,
    parsed: ParsedStructure,
    pdb_id: str | None = None,
) -> tuple[Structure, bool]:
    """Ayni oturumda ayni SHA-256 varsa mevcut kaydi dondurur, yoksa yenisini olusturur.

    Returns:
        (Structure nesnesi, yeni_olusturuldu_mu) ikilisi.
    """
    existing = db.scalar(
        select(Structure)
        .options(selectinload(Structure.chains))
        .where(
            Structure.session_id == session_id,
            Structure.sha256 == parsed.sha256,
        )
    )
    if existing is not None:
        return existing, False

    structure = Structure(
        session_id=session_id,
        source=source,
        pdb_id=pdb_id,
        name=name,
        title=parsed.title,
        method=parsed.method,
        resolution_angstrom=parsed.resolution_angstrom,
        pdb_text=parsed.pdb_text,
        sha256=parsed.sha256,
        n_chains=parsed.n_chains,
        n_residues=parsed.n_residues,
        n_atoms=parsed.n_atoms,
    )
    for chain_summary in parsed.chains:
        structure.chains.append(
            Chain(
                chain_id=chain_summary.chain_id,
                n_residues=chain_summary.n_residues,
                sequence=chain_summary.sequence,
            )
        )

    db.add(structure)
    db.commit()
    db.refresh(structure)
    return get_structure_for_session(db, structure.id, session_id), True


def list_structures_for_session(db: Session, session_id: str) -> list[Structure]:
    """Oturuma ait yapilar ile gomulu salt-okunur ornekleri listeler."""
    stmt = (
        select(Structure)
        .options(selectinload(Structure.chains))
        .where(or_(Structure.session_id == session_id, Structure.session_id.is_(None)))
        .order_by(Structure.id.asc())
    )
    return list(db.scalars(stmt).all())


def get_structure_for_session(db: Session, structure_id: int, session_id: str) -> Structure:
    """Oturumun erisebilecegi tekil yapiyi dondurur; yoksa StructureNotFoundError firlatir."""
    stmt = (
        select(Structure)
        .options(selectinload(Structure.chains))
        .where(
            Structure.id == structure_id,
            or_(Structure.session_id == session_id, Structure.session_id.is_(None)),
        )
    )
    structure = db.scalar(stmt)
    if structure is None:
        raise StructureNotFoundError(f"ID={structure_id} olan yapi bulunamadi.")
    return structure


def delete_structure_for_session(db: Session, structure_id: int, session_id: str) -> None:
    """Oturuma ait yapiyi siler; gomulu ornekse ReadOnlyStructureError firlatir."""
    structure = get_structure_for_session(db, structure_id, session_id)
    if structure.session_id is None:
        raise ReadOnlyStructureError("Gomulu ornek yapilar silinemez.")
    db.delete(structure)
    db.commit()


def get_cached_analysis(
    db: Session,
    structure_id: int,
    kind: str,
    params: dict[str, Any],
) -> dict[str, Any] | None:
    """Onbellege alinmis analiz sonucu varsa dondurur."""
    params_hash = compute_params_hash(params)
    cached = db.scalar(
        select(Analysis).where(
            Analysis.structure_id == structure_id,
            Analysis.kind == kind,
            Analysis.params_hash == params_hash,
        )
    )
    return cached.result_json if cached is not None else None


def save_analysis_cache(
    db: Session,
    structure_id: int,
    kind: str,
    params: dict[str, Any],
    result: dict[str, Any],
) -> Analysis:
    """Hesaplanan analiz sonucunu veritabaninda onbellege kaydeder."""
    params_hash = compute_params_hash(params)
    existing = db.scalar(
        select(Analysis).where(
            Analysis.structure_id == structure_id,
            Analysis.kind == kind,
            Analysis.params_hash == params_hash,
        )
    )
    if existing is not None:
        existing.result_json = result
        db.commit()
        db.refresh(existing)
        return existing

    entry = Analysis(
        structure_id=structure_id,
        kind=kind,
        params_hash=params_hash,
        params_json=params,
        result_json=result,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def create_comparison(
    db: Session,
    *,
    structure_a_id: int,
    structure_b_id: int,
    chain_a: str,
    chain_b: str,
    aligned_residues: int,
    sequence_identity: float,
    rmsd_angstrom: float,
    rotation_matrix: list[list[float]],
    translation_vector: list[float],
) -> Comparison:
    """Yapi karsilastirma sonucunu kaydeder."""
    comp = Comparison(
        structure_a_id=structure_a_id,
        structure_b_id=structure_b_id,
        chain_a=chain_a,
        chain_b=chain_b,
        aligned_residues=aligned_residues,
        sequence_identity=sequence_identity,
        rmsd_angstrom=rmsd_angstrom,
        rotation_json=rotation_matrix,
        translation_json=translation_vector,
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return comp


def get_comparison_for_session(db: Session, comparison_id: int, session_id: str) -> Comparison:
    """Oturumun erisebilecegi karsilastirma kaydini dondurur."""
    comp = db.scalar(select(Comparison).where(Comparison.id == comparison_id))
    if comp is None:
        raise ComparisonNotFoundError(f"ID={comparison_id} olan karsilastirma bulunamadi.")
    # Her iki yapinin da bu oturuma gorunur oldugunu dogrula
    get_structure_for_session(db, comp.structure_a_id, session_id)
    get_structure_for_session(db, comp.structure_b_id, session_id)
    return comp


def list_comparisons_for_session(db: Session, session_id: str) -> list[Comparison]:
    """Oturumun erisebildigi yapilara ait karsilastirmalari listeler."""
    visible_ids = {s.id for s in list_structures_for_session(db, session_id)}
    all_comps = list(db.scalars(select(Comparison).order_by(Comparison.id.asc())).all())
    return [
        c for c in all_comps if c.structure_a_id in visible_ids and c.structure_b_id in visible_ids
    ]
