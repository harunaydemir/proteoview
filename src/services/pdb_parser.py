"""PDB metnini ayrıştırır, doğrular ve özet bilgileri çıkarır.

Bu modül FastAPI veya veritabanına bağımlı değildir (saf servis katmanı).
Yalnızca ilk model ve standart amino asit kalıntıları dikkate alınır.
"""

from dataclasses import dataclass
from io import StringIO

from Bio.PDB import PDBParser
from Bio.PDB.Structure import Structure

from src.errors import InvalidPdbFileError

AMINO_ACIDS: dict[str, str] = {
    "ALA": "A",
    "ARG": "R",
    "ASN": "N",
    "ASP": "D",
    "CYS": "C",
    "GLN": "Q",
    "GLU": "E",
    "GLY": "G",
    "HIS": "H",
    "ILE": "I",
    "LEU": "L",
    "LYS": "K",
    "MET": "M",
    "PHE": "F",
    "PRO": "P",
    "SER": "S",
    "THR": "T",
    "TRP": "W",
    "TYR": "Y",
    "VAL": "V",
}


@dataclass(frozen=True)
class ChainInfo:
    """Bir zincirin özeti."""

    chain_id: str
    n_residues: int
    sequence: str


@dataclass(frozen=True)
class ParsedStructure:
    """Ayrıştırılmış yapının özeti ve Bio.PDB nesnesi."""

    structure: Structure
    chains: list[ChainInfo]
    n_residues: int
    n_atoms: int
    skipped_residues: int
    title: str
    method: str
    resolution: float | None


def is_standard_residue(residue) -> bool:  # noqa: ANN001
    """Heteroatom olmayan (ATOM kaydı) standart amino asit mi?"""
    return residue.id[0] == " " and residue.get_resname() in AMINO_ACIDS


def parse_pdb(text: str) -> ParsedStructure:
    """PDB metnini ayrıştırır; geçersizse InvalidPdbFileError fırlatır."""
    if not text.strip():
        raise InvalidPdbFileError("Dosya boş.")

    parser = PDBParser(QUIET=True)
    try:
        structure = parser.get_structure("structure", StringIO(text))
    except Exception as exc:  # Biopython çeşitli istisnalar fırlatabilir
        raise InvalidPdbFileError("Dosya geçerli bir PDB dosyası olarak okunamadı.") from exc

    models = list(structure)
    if not models:
        raise InvalidPdbFileError("Dosyada yapı (model) bulunamadı.")
    model = models[0]  # yalnızca ilk model analiz edilir

    chains: list[ChainInfo] = []
    n_atoms = 0
    skipped = 0
    for chain in model:
        letters: list[str] = []
        for residue in chain:
            if not is_standard_residue(residue):
                continue
            if "CA" not in residue:
                skipped += 1
                continue
            letters.append(AMINO_ACIDS[residue.get_resname()])
            n_atoms += len(residue)
        if letters:
            chains.append(
                ChainInfo(
                    chain_id=chain.id,
                    n_residues=len(letters),
                    sequence="".join(letters),
                )
            )

    if not chains:
        raise InvalidPdbFileError("Dosyada analiz edilebilir amino asit zinciri bulunamadı.")

    header = parser.get_header() or {}
    return ParsedStructure(
        structure=structure,
        chains=chains,
        n_residues=sum(c.n_residues for c in chains),
        n_atoms=n_atoms,
        skipped_residues=skipped,
        title=(header.get("name") or "").strip(),
        method=(header.get("structure_method") or "").strip(),
        resolution=header.get("resolution"),
    )
