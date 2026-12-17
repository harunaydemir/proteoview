"""İki yapının sekans hizalamasına dayalı süperpozisyonu ve RMSD hesabı.

Yöntem: seçilen zincirlerin dizileri global hizalanır (BLOSUM62), hizalanan kalıntı
çiftlerinin Cα atomları üzerinden Kabsch süperpozisyonu (Bio.PDB.Superimposer) yapılır.
Karşılaştırma DİZİ TABANLIDIR: dizisi çok farklı ama yapısal olarak benzer (uzak homolog)
proteinler desteklenmez. Bu modül FastAPI veya veritabanına bağımlı değildir.
"""

from dataclasses import dataclass
from functools import lru_cache
from io import StringIO

import numpy as np
from Bio import Align
from Bio.Align import substitution_matrices
from Bio.PDB import PDBIO, Superimposer
from Bio.PDB.Structure import Structure

from src.errors import ChainNotFoundError, SequencesNotSimilarError
from src.services.pdb_parser import AMINO_ACIDS, is_standard_residue, parse_pdb


@dataclass(frozen=True)
class SuperpositionResult:
    chain_a: str
    chain_b: str
    aligned_residues: int
    sequence_identity: float  # özdeş eşleşme / kısa dizinin uzunluğu (0-1)
    rmsd_angstrom: float
    rotation: list[list[float]]  # x' = x · R + t
    translation: list[float]


@lru_cache(maxsize=1)
def _blosum62():  # noqa: ANN202
    return substitution_matrices.load("BLOSUM62")


def align_sequences(seq_a: str, seq_b: str) -> list[tuple[int, int]]:
    """Global hizalama (BLOSUM62, gap açma -10, uzatma -0.5); eşleşen (i, j) indeks çiftleri."""
    aligner = Align.PairwiseAligner()
    aligner.mode = "global"
    aligner.substitution_matrix = _blosum62()
    aligner.open_gap_score = -10.0
    aligner.extend_gap_score = -0.5

    alignment = aligner.align(seq_a, seq_b)[0]
    pairs: list[tuple[int, int]] = []
    for (a_start, a_end), (b_start, b_end) in zip(
        alignment.aligned[0], alignment.aligned[1], strict=True
    ):
        pairs.extend(
            zip(range(int(a_start), int(a_end)), range(int(b_start), int(b_end)), strict=True)
        )
    return pairs


def _select_chain(structure: Structure, chain_id: str | None) -> tuple[str, list]:
    """Karşılaştırılacak zincir: verilen kimlik veya ilk amino asitli zincir."""
    model = next(iter(structure))
    for chain in model:
        if chain_id is not None and chain.id != chain_id:
            continue
        residues = [r for r in chain if is_standard_residue(r) and "CA" in r]
        if residues:
            return chain.id, residues
    if chain_id is None:
        raise ChainNotFoundError("Yapıda karşılaştırılabilir bir amino asit zinciri bulunamadı.")
    raise ChainNotFoundError(f"'{chain_id}' zinciri yapıda bulunamadı veya amino asit içermiyor.")


def _sequence(residues: list) -> str:
    return "".join(AMINO_ACIDS[r.get_resname()] for r in residues)


def superimpose(
    structure_a: Structure,
    structure_b: Structure,
    chain_a: str | None = None,
    chain_b: str | None = None,
    *,
    min_aligned: int = 10,
    min_identity: float = 0.30,
) -> SuperpositionResult:
    """B'yi A'ya hizalayan dönüşümü ve RMSD'yi hesaplar (yapılar değiştirilmez)."""
    id_a, residues_a = _select_chain(structure_a, chain_a)
    id_b, residues_b = _select_chain(structure_b, chain_b)
    seq_a, seq_b = _sequence(residues_a), _sequence(residues_b)

    pairs = align_sequences(seq_a, seq_b)
    identical = sum(seq_a[i] == seq_b[j] for i, j in pairs)
    identity = identical / min(len(seq_a), len(seq_b))

    if len(pairs) < min_aligned or identity < min_identity:
        raise SequencesNotSimilarError(
            "Zincirler arasında yeterli dizi benzerliği yok "
            f"(özdeşlik %{identity * 100:.0f}, en az %{min_identity * 100:.0f} gerekli; "
            f"eşleşen kalıntı {len(pairs)}, en az {min_aligned} gerekli)."
        )

    fixed = [residues_a[i]["CA"] for i, _ in pairs]
    moving = [residues_b[j]["CA"] for _, j in pairs]
    superimposer = Superimposer()
    superimposer.set_atoms(fixed, moving)
    rotation, translation = superimposer.rotran

    return SuperpositionResult(
        chain_a=id_a,
        chain_b=id_b,
        aligned_residues=len(pairs),
        sequence_identity=round(identity, 4),
        rmsd_angstrom=round(float(superimposer.rms), 3),
        rotation=[[float(x) for x in row] for row in rotation],
        translation=[float(x) for x in translation],
    )


def apply_transform(
    structure: Structure, rotation: list[list[float]], translation: list[float]
) -> None:
    """Yapının tüm atomlarına x' = x · R + t dönüşümünü yerinde uygular."""
    rot = np.array(rotation, dtype=float)
    tran = np.array(translation, dtype=float)
    for atom in structure.get_atoms():
        atom.set_coord(np.dot(atom.coord, rot) + tran)


def transform_pdb_text(pdb_text: str, rotation: list[list[float]], translation: list[float]) -> str:
    """PDB metnini ayrıştırır, dönüşümü uygular ve yeni PDB metni olarak döndürür."""
    structure = parse_pdb(pdb_text).structure
    apply_transform(structure, rotation, translation)
    writer = PDBIO()
    writer.set_structure(structure)
    buffer = StringIO()
    writer.save(buffer)
    return buffer.getvalue()
