"""PDB dosyalarını ayrıştırma, doğrulama ve meta veri çıkarma servisi."""

from __future__ import annotations

import hashlib
import io
import warnings
from dataclasses import dataclass, field

from Bio.PDB import PDBParser
from Bio.PDB.PDBExceptions import PDBConstructionWarning
from Bio.PDB.Polypeptide import is_aa
from Bio.PDB.Structure import Structure
from Bio.SeqUtils import seq1

from src.errors import InvalidPdbFileError


@dataclass(frozen=True)
class ChainSummary:
    """Tek bir polipeptit zincirinin özet bilgisi."""

    chain_id: str
    n_residues: int
    sequence: str


@dataclass(frozen=True)
class ParsedStructure:
    """Ayrıştırılmış ve doğrulanmış PDB yapısının tüm meta verileri."""

    structure: Structure
    pdb_text: str
    sha256: str
    title: str | None
    method: str | None
    resolution_angstrom: float | None
    n_chains: int
    n_residues: int
    n_atoms: int
    skipped_residues: int
    chains: list[ChainSummary] = field(default_factory=list)


def compute_sha256(pdb_text: str) -> str:
    """PDB metninin SHA-256 özetini küçük harfli onaltılık dizge olarak döndürür."""
    normalized = pdb_text.replace("\r\n", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def parse_pdb_text(pdb_text: str, structure_id: str = "query") -> ParsedStructure:
    """Ham PDB metnini ayrıştırır, doğrular ve zincir/meta veri özetini çıkarır.

    Kurallar:
    - Yalnızca ilk model (model 0) analiz edilir.
    - Yalnızca standart amino asit kalıntıları dikkate alınır (su, ligand hariç).
    - Cα atomu eksik olan standart kalıntılar atlanır ve skipped_residues sayacına eklenir.
    """
    if not pdb_text or not pdb_text.strip():
        raise InvalidPdbFileError("PDB içeriği boş olamaz.")

    normalized_text = pdb_text.replace("\r\n", "\n")
    parser = PDBParser(QUIET=True)

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", PDBConstructionWarning)
            structure = parser.get_structure(structure_id, io.StringIO(normalized_text))
    except Exception as exc:
        raise InvalidPdbFileError(f"PDB dosyası ayrıştırılamadı: {exc}") from exc

    models = list(structure.get_models())
    if not models:
        raise InvalidPdbFileError("PDB dosyasında geçerli bir atom modeli bulunamadı.")

    first_model = models[0]
    chains_summary: list[ChainSummary] = []
    total_residues = 0
    total_atoms = 0
    skipped_residues = 0

    for chain in first_model.get_chains():
        chain_id = chain.id.strip() or "A"
        seq_chars: list[str] = []
        valid_residues_in_chain = 0

        for residue in chain.get_residues():
            hetflag = residue.id[0]
            if hetflag != " ":
                continue
            if not is_aa(residue, standard=True):
                continue

            if "CA" not in residue:
                skipped_residues += 1
                continue

            valid_residues_in_chain += 1
            total_atoms += len(residue)
            seq_chars.append(seq1(residue.get_resname(), undef_code="X"))

        if valid_residues_in_chain > 0:
            chains_summary.append(
                ChainSummary(
                    chain_id=chain_id,
                    n_residues=valid_residues_in_chain,
                    sequence="".join(seq_chars),
                )
            )
            total_residues += valid_residues_in_chain

    if total_residues == 0:
        raise InvalidPdbFileError(
            "PDB dosyasında Cα atomuna sahip standart amino asit kalıntısı bulunamadı."
        )

    header = structure.header or {}
    raw_title = (header.get("name") or "").strip()
    title = raw_title if raw_title else None

    raw_method = (header.get("structure_method") or "").strip()
    method = raw_method if raw_method and raw_method.lower() != "unknown" else None

    raw_res = header.get("resolution")
    resolution_angstrom: float | None = None
    if isinstance(raw_res, (int, float)) and raw_res > 0:
        resolution_angstrom = round(float(raw_res), 3)

    return ParsedStructure(
        structure=structure,
        pdb_text=normalized_text,
        sha256=compute_sha256(normalized_text),
        title=title,
        method=method,
        resolution_angstrom=resolution_angstrom,
        n_chains=len(chains_summary),
        n_residues=total_residues,
        n_atoms=total_atoms,
        skipped_residues=skipped_residues,
        chains=chains_summary,
    )
