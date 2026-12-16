"""Yapı yükleme (PDB ID / dosya), listeleme, görüntüleme ve silme uç noktaları."""

from pathlib import PureWindowsPath
from typing import Annotated

from fastapi import APIRouter, File, Response, UploadFile
from fastapi.responses import PlainTextResponse

from src import crud
from src.config import get_settings
from src.deps import DbSession, SessionId
from src.errors import FileTooLargeError, ReadOnlyStructureError, StructureNotFoundError
from src.models import Structure
from src.schemas import PdbIdRequest, StructureDetail, StructureSummary
from src.services.pdb_parser import parse_pdb
from src.services.rcsb_client import fetch_pdb, normalize_pdb_id

router = APIRouter(prefix="/api/structures", tags=["structures"])


def _max_bytes() -> int:
    return get_settings().max_upload_mb * 1024 * 1024


def _too_large() -> FileTooLargeError:
    limit = get_settings().max_upload_mb
    return FileTooLargeError(f"Dosya çok büyük. En fazla {limit} MB yüklenebilir.")


def _get_or_404(db: DbSession, structure_id: int, session_id: str) -> Structure:
    structure = crud.get_visible_structure(db, structure_id, session_id)
    if structure is None:
        raise StructureNotFoundError(f"{structure_id} numaralı yapı bulunamadı.")
    return structure


@router.get("", response_model=list[StructureSummary])
def list_structures(db: DbSession, session_id: SessionId) -> list[Structure]:
    """Gömülü örnekler ve bu oturumun yüklediği yapılar."""
    return crud.list_structures(db, session_id)


@router.post("", response_model=StructureDetail, status_code=201)
def add_from_rcsb(
    body: PdbIdRequest, response: Response, db: DbSession, session_id: SessionId
) -> Structure:
    """PDB ID ile yapıyı RCSB PDB'den yükler (zaten varsa 200 döner)."""
    settings = get_settings()
    pdb_id = normalize_pdb_id(body.pdb_id)

    existing = crud.find_visible_by_pdb_id(db, session_id, pdb_id)
    if existing is not None:
        response.status_code = 200
        return existing

    text = fetch_pdb(
        pdb_id,
        base_url=settings.rcsb_base_url,
        timeout=settings.rcsb_timeout_seconds,
    )
    if len(text) > _max_bytes():
        raise _too_large()
    parsed = parse_pdb(text)

    duplicate = crud.find_by_hash(db, session_id, crud.sha256_hex(text))
    if duplicate is not None:
        response.status_code = 200
        return duplicate

    return crud.create_structure(
        db,
        parsed=parsed,
        pdb_text=text,
        session_id=session_id,
        source="rcsb",
        pdb_id=pdb_id,
        name=pdb_id,
    )


@router.post("/upload", response_model=StructureDetail, status_code=201)
def upload_structure(
    file: Annotated[UploadFile, File()],
    response: Response,
    db: DbSession,
    session_id: SessionId,
) -> Structure:
    """Bir .pdb dosyası yükler (aynı içerik zaten varsa 200 döner)."""
    limit = _max_bytes()
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise _too_large()

    text = data.decode("utf-8", errors="replace")
    parsed = parse_pdb(text)

    duplicate = crud.find_by_hash(db, session_id, crud.sha256_hex(text))
    if duplicate is not None:
        response.status_code = 200
        return duplicate

    name = PureWindowsPath(file.filename or "yukleme.pdb").name or "yukleme.pdb"
    return crud.create_structure(
        db,
        parsed=parsed,
        pdb_text=text,
        session_id=session_id,
        source="upload",
        pdb_id=None,
        name=name,
    )


@router.get("/{structure_id}", response_model=StructureDetail)
def get_structure(structure_id: int, db: DbSession, session_id: SessionId) -> Structure:
    return _get_or_404(db, structure_id, session_id)


@router.get("/{structure_id}/pdb", response_class=PlainTextResponse)
def get_structure_pdb(structure_id: int, db: DbSession, session_id: SessionId) -> str:
    """Ham PDB metni (3B görüntüleyici için)."""
    return _get_or_404(db, structure_id, session_id).pdb_text


@router.delete("/{structure_id}", status_code=204)
def delete_structure(structure_id: int, db: DbSession, session_id: SessionId) -> None:
    structure = _get_or_404(db, structure_id, session_id)
    if structure.read_only:
        raise ReadOnlyStructureError("Gömülü örnek yapılar silinemez.")
    crud.delete_structure(db, structure)
