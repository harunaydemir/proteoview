"""Yapı karşılaştırma (süperpozisyon, RMSD) uç noktaları."""

from fastapi import APIRouter, Response
from fastapi.responses import PlainTextResponse

from src import crud
from src.config import get_settings
from src.deps import DbSession, SessionId, get_structure_or_404
from src.errors import ComparisonNotFoundError, StructureNotFoundError
from src.models import Comparison
from src.schemas import ComparisonOut, ComparisonRequest
from src.services.pdb_parser import parse_pdb
from src.services.superposition import superimpose, transform_pdb_text

router = APIRouter(prefix="/api/comparisons", tags=["comparisons"])


def _get_comparison_or_404(db: DbSession, comparison_id: int, session_id: str) -> Comparison:
    comparison = crud.get_visible_comparison(db, comparison_id, session_id)
    if comparison is None:
        raise ComparisonNotFoundError(f"{comparison_id} numaralı karşılaştırma bulunamadı.")
    return comparison


@router.post("", response_model=ComparisonOut, status_code=201)
def create_comparison(
    body: ComparisonRequest, response: Response, db: DbSession, session_id: SessionId
) -> Comparison:
    """İki yapıyı (seçili zincirler) hizalar ve RMSD hesaplar (aynı çift varsa 200 döner)."""
    structure_a = get_structure_or_404(db, body.structure_a_id, session_id)
    structure_b = get_structure_or_404(db, body.structure_b_id, session_id)
    settings = get_settings()

    result = superimpose(
        parse_pdb(structure_a.pdb_text).structure,
        parse_pdb(structure_b.pdb_text).structure,
        body.chain_a,
        body.chain_b,
        min_aligned=settings.min_aligned_residues,
        min_identity=settings.min_sequence_identity,
    )

    existing = crud.find_comparison(
        db, structure_a.id, structure_b.id, result.chain_a, result.chain_b
    )
    if existing is not None:
        response.status_code = 200
        return existing

    return crud.create_comparison(
        db,
        structure_a_id=structure_a.id,
        structure_b_id=structure_b.id,
        chain_a=result.chain_a,
        chain_b=result.chain_b,
        aligned_residues=result.aligned_residues,
        sequence_identity=result.sequence_identity,
        rmsd_angstrom=result.rmsd_angstrom,
        rotation=result.rotation,
        translation=result.translation,
    )


@router.get("", response_model=list[ComparisonOut])
def list_comparisons(db: DbSession, session_id: SessionId) -> list[Comparison]:
    return crud.list_comparisons(db, session_id)


@router.get("/{comparison_id}", response_model=ComparisonOut)
def get_comparison(comparison_id: int, db: DbSession, session_id: SessionId) -> Comparison:
    return _get_comparison_or_404(db, comparison_id, session_id)


@router.get("/{comparison_id}/pdb", response_class=PlainTextResponse)
def get_comparison_pdb(comparison_id: int, db: DbSession, session_id: SessionId) -> str:
    """Yapı B'nin, yapı A'ya hizalanmış hâli (PDB metni); 3B üst üste bindirme için."""
    comparison = _get_comparison_or_404(db, comparison_id, session_id)
    structure_b = crud.get_visible_structure(db, comparison.structure_b_id, session_id)
    if structure_b is None:
        raise StructureNotFoundError("Karşılaştırmadaki yapı bulunamadı.")
    return transform_pdb_text(
        structure_b.pdb_text, comparison.rotation_json, comparison.translation_json
    )
