"""Ramachandran (φ/ψ) hesabı ve basitleştirilmiş bölge sınıflandırması.

UYARI: Bölgeler MolProbity gibi deneysel olasılık yüzeylerinden türetilmemiştir;
elle tanımlanmış basitleştirilmiş dikdörtgenlerdir. Eğitim/ön inceleme amaçlıdır.
Bu modül FastAPI veya veritabanına bağımlı değildir.
"""

import math
from dataclasses import dataclass

from Bio.PDB.Structure import Structure
from Bio.PDB.vectors import calc_dihedral

from src.errors import ChainNotFoundError
from src.services.pdb_parser import is_standard_residue

# Ardışık iki kalıntı arasındaki C–N peptit bağı en fazla bu kadar uzak olabilir (Å).
PEPTIDE_BOND_MAX_DISTANCE = 2.0


@dataclass(frozen=True)
class Region:
    """φ/ψ düzleminde dikdörtgen bölge (derece)."""

    label: str  # "favored" | "allowed"
    name: str
    phi_min: float
    phi_max: float
    psi_min: float
    psi_max: float


REGIONS: tuple[Region, ...] = (
    Region("favored", "beta", -180, -45, 90, 180),
    Region("favored", "beta_wrap", -180, -45, -180, -170),
    Region("favored", "alpha_right", -100, -45, -70, -10),
    Region("allowed", "left_broad", -180, -45, -120, 180),
    Region("allowed", "alpha_left", 40, 80, 0, 80),
)


@dataclass(frozen=True)
class RamachandranPoint:
    chain_id: str
    res_seq: int
    icode: str
    res_name: str
    phi_deg: float
    psi_deg: float
    region: str  # favored | allowed | outlier


@dataclass(frozen=True)
class RamachandranResult:
    points: list[RamachandranPoint]
    favored: int
    allowed: int
    outlier: int
    skipped_residues: int  # φ/ψ hesaplanamayan kalıntılar (uçlar, kopukluklar, eksik atomlar)


def _inside(region: Region, phi: float, psi: float) -> bool:
    return region.phi_min <= phi <= region.phi_max and region.psi_min <= psi <= region.psi_max


def classify(phi: float, psi: float, res_name: str) -> str:
    """Bir (φ, ψ) çiftini favored / allowed / outlier olarak sınıflandırır.

    Glisin simetrik olduğundan hiçbir zaman "outlier" sayılmaz.
    """
    for label in ("favored", "allowed"):
        if any(r.label == label and _inside(r, phi, psi) for r in REGIONS):
            return label
    return "allowed" if res_name == "GLY" else "outlier"


def _backbone(residue):  # noqa: ANN001, ANN202
    try:
        return residue["N"], residue["CA"], residue["C"]
    except KeyError:
        return None


def _point(chain_id: str, residues: list, index: int) -> RamachandranPoint | None:
    """Bir kalıntının φ/ψ noktası; hesaplanamıyorsa None."""
    if index == 0 or index == len(residues) - 1:
        return None
    current = _backbone(residues[index])
    previous = _backbone(residues[index - 1])
    following = _backbone(residues[index + 1])
    if current is None or previous is None or following is None:
        return None

    n, ca, c = current
    if (previous[2] - n) > PEPTIDE_BOND_MAX_DISTANCE:
        return None  # zincirde kopukluk
    if (c - following[0]) > PEPTIDE_BOND_MAX_DISTANCE:
        return None

    phi = math.degrees(
        calc_dihedral(previous[2].get_vector(), n.get_vector(), ca.get_vector(), c.get_vector())
    )
    psi = math.degrees(
        calc_dihedral(n.get_vector(), ca.get_vector(), c.get_vector(), following[0].get_vector())
    )
    residue = residues[index]
    res_name = residue.get_resname()
    return RamachandranPoint(
        chain_id=chain_id,
        res_seq=residue.id[1],
        icode=residue.id[2].strip(),
        res_name=res_name,
        phi_deg=round(phi, 2),
        psi_deg=round(psi, 2),
        region=classify(phi, psi, res_name),
    )


def compute_ramachandran(structure: Structure, chain_id: str | None = None) -> RamachandranResult:
    """İlk modeldeki standart kalıntılar için φ/ψ açılarını ve bölge sınıflarını hesaplar."""
    model = next(iter(structure))
    chains = [c for c in model if chain_id is None or c.id == chain_id]
    if chain_id is not None and not chains:
        raise ChainNotFoundError(f"'{chain_id}' zinciri yapıda bulunamadı.")

    points: list[RamachandranPoint] = []
    total_residues = 0
    for chain in chains:
        residues = [r for r in chain if is_standard_residue(r)]
        total_residues += len(residues)
        for index in range(len(residues)):
            point = _point(chain.id, residues, index)
            if point is not None:
                points.append(point)

    return RamachandranResult(
        points=points,
        favored=sum(p.region == "favored" for p in points),
        allowed=sum(p.region == "allowed" for p in points),
        outlier=sum(p.region == "outlier" for p in points),
        skipped_residues=total_residues - len(points),
    )
