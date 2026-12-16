"""Yapı analizi uç noktaları: Ramachandran ve Cα temas haritası."""

from fastapi import APIRouter

from src.deps import DbSession, SessionId, get_structure_or_404
from src.schemas import (
    ContactMapOut,
    ContactOut,
    ContactResidueOut,
    RamachandranOut,
    RamachandranPointOut,
    RamachandranSummary,
    RegionOut,
)
from src.services.contact_map import compute_contact_map
from src.services.pdb_parser import parse_pdb
from src.services.ramachandran import REGIONS, compute_ramachandran

router = APIRouter(prefix="/api/structures", tags=["analysis"])


@router.get("/{structure_id}/ramachandran", response_model=RamachandranOut)
def ramachandran(
    structure_id: int,
    db: DbSession,
    session_id: SessionId,
    chain: str | None = None,
) -> RamachandranOut:
    """φ/ψ açıları ve basitleştirilmiş bölge sınıflandırması (favored/allowed/outlier)."""
    stored = get_structure_or_404(db, structure_id, session_id)
    result = compute_ramachandran(parse_pdb(stored.pdb_text).structure, chain)
    return RamachandranOut(
        structure_id=structure_id,
        chain=chain,
        summary=RamachandranSummary(
            total=len(result.points),
            favored=result.favored,
            allowed=result.allowed,
            outlier=result.outlier,
            skipped_residues=result.skipped_residues,
        ),
        points=[
            RamachandranPointOut.model_validate(p, from_attributes=True) for p in result.points
        ],
        regions=[RegionOut.model_validate(r, from_attributes=True) for r in REGIONS],
    )


@router.get("/{structure_id}/contact-map", response_model=ContactMapOut)
def contact_map(
    structure_id: int,
    db: DbSession,
    session_id: SessionId,
    cutoff: float = 8.0,
    chain: str | None = None,
) -> ContactMapOut:
    """Cα–Cα mesafesi eşik değerinin altında kalan kalıntı çiftleri (seyrek liste)."""
    stored = get_structure_or_404(db, structure_id, session_id)
    result = compute_contact_map(parse_pdb(stored.pdb_text).structure, cutoff, chain)
    return ContactMapOut(
        structure_id=structure_id,
        chain=chain,
        cutoff_angstrom=result.cutoff_angstrom,
        n_residues=len(result.residues),
        residues=[
            ContactResidueOut.model_validate(r, from_attributes=True) for r in result.residues
        ],
        contacts=[ContactOut.model_validate(c, from_attributes=True) for c in result.contacts],
    )
