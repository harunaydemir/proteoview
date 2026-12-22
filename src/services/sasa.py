"""Kalıntı bazlı çözücüye açık yüzey alanı (SASA), Shrake-Rupley yöntemi.

Hesap ilk modelin standart amino asit kalıntıları üzerinde yapılır; su, ligand ve
iyonlar hesaba katılmaz. Zincir seçildiğinde bile diğer zincirler yüzeyi örttüğü için
hesaba katılır, yalnızca seçilen zincirin kalıntıları döndürülür.
Bu modül FastAPI veya veritabanına bağımlı değildir.
"""

from dataclasses import dataclass

from Bio.PDB.Model import Model
from Bio.PDB.SASA import ShrakeRupley
from Bio.PDB.Structure import Structure

from src.errors import ChainNotFoundError, InvalidParameterError
from src.services.pdb_parser import is_standard_residue

DEFAULT_PROBE_RADIUS = 1.4
MIN_PROBE_RADIUS = 0.5
MAX_PROBE_RADIUS = 3.0
SPHERE_POINTS = 100
DECIMALS = 2


@dataclass(frozen=True)
class ResidueSasa:
    chain_id: str
    res_seq: int
    icode: str
    res_name: str
    sasa_angstrom2: float


@dataclass(frozen=True)
class SasaResult:
    probe_radius_angstrom: float
    total_angstrom2: float
    residues: list[ResidueSasa]


def _protein_only(model: Model) -> Model:
    """Modelin yalnızca standart amino asit kalıntılarını içeren kopyası."""
    copy = model.copy()
    for chain in list(copy):
        for residue in list(chain):
            if not is_standard_residue(residue):
                chain.detach_child(residue.id)
        if len(chain) == 0:
            copy.detach_child(chain.id)
    return copy


def compute_sasa(
    structure: Structure,
    probe_radius: float = DEFAULT_PROBE_RADIUS,
    chain_id: str | None = None,
) -> SasaResult:
    """Kalıntı başına SASA (Å²) ve toplamını döndürür."""
    if not MIN_PROBE_RADIUS <= probe_radius <= MAX_PROBE_RADIUS:
        raise InvalidParameterError(
            f"Prob yarıçapı {MIN_PROBE_RADIUS:g} ile {MAX_PROBE_RADIUS:g} Å arasında olmalıdır."
        )

    model = next(iter(structure))
    if chain_id is not None and chain_id not in model:
        raise ChainNotFoundError(f"'{chain_id}' zinciri yapıda bulunamadı.")

    protein = _protein_only(model)
    ShrakeRupley(probe_radius=probe_radius, n_points=SPHERE_POINTS).compute(protein, level="R")

    residues = [
        ResidueSasa(
            chain_id=chain.id,
            res_seq=residue.id[1],
            icode=residue.id[2].strip(),
            res_name=residue.get_resname(),
            sasa_angstrom2=round(float(residue.sasa), DECIMALS),
        )
        for chain in protein
        if chain_id is None or chain.id == chain_id
        for residue in chain
    ]
    total = round(sum(r.sasa_angstrom2 for r in residues), DECIMALS)
    return SasaResult(probe_radius_angstrom=probe_radius, total_angstrom2=total, residues=residues)
