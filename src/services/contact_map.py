"""Cα–Cα temas haritası hesabı. FastAPI veya veritabanına bağımlı değildir."""

from dataclasses import dataclass

import numpy as np
from Bio.PDB.Structure import Structure

from src.errors import ChainNotFoundError, InvalidParameterError
from src.services.pdb_parser import is_standard_residue

MIN_CUTOFF = 4.0
MAX_CUTOFF = 15.0
# Aynı zincirde bu kadardan yakın kalıntı çiftleri (j - i < 3) temas sayılmaz (bağ komşulukları).
MIN_SEQUENCE_SEPARATION = 3
# Bellek/süre koruması: bundan büyük seçimlerde kullanıcı zincir seçmelidir.
MAX_RESIDUES = 3000


@dataclass(frozen=True)
class ResidueRef:
    index: int
    chain_id: str
    res_seq: int
    icode: str
    res_name: str


@dataclass(frozen=True)
class Contact:
    i: int
    j: int
    distance_angstrom: float


@dataclass(frozen=True)
class ContactMapResult:
    cutoff_angstrom: float
    residues: list[ResidueRef]
    contacts: list[Contact]


def compute_contact_map(
    structure: Structure, cutoff: float = 8.0, chain_id: str | None = None
) -> ContactMapResult:
    """Eşik mesafesinin altındaki Cα çiftlerini seyrek liste olarak döndürür (i < j)."""
    if not MIN_CUTOFF <= cutoff <= MAX_CUTOFF:
        raise InvalidParameterError(
            f"Eşik değeri {MIN_CUTOFF:g} ile {MAX_CUTOFF:g} Å arasında olmalıdır."
        )

    model = next(iter(structure))
    chains = [c for c in model if chain_id is None or c.id == chain_id]
    if chain_id is not None and not chains:
        raise ChainNotFoundError(f"'{chain_id}' zinciri yapıda bulunamadı.")

    refs: list[ResidueRef] = []
    coords: list[np.ndarray] = []
    for chain in chains:
        for residue in chain:
            if is_standard_residue(residue) and "CA" in residue:
                refs.append(
                    ResidueRef(
                        index=len(refs),
                        chain_id=chain.id,
                        res_seq=residue.id[1],
                        icode=residue.id[2].strip(),
                        res_name=residue.get_resname(),
                    )
                )
                coords.append(residue["CA"].coord)

    if len(refs) > MAX_RESIDUES:
        raise InvalidParameterError(
            f"Seçim çok büyük ({len(refs)} kalıntı). Lütfen tek bir zincir seçin."
        )

    contacts: list[Contact] = []
    if len(refs) > 1:
        xyz = np.array(coords, dtype=float)
        for i in range(len(refs) - 1):
            distances = np.sqrt(((xyz[i + 1 :] - xyz[i]) ** 2).sum(axis=1))
            for offset in np.nonzero(distances <= cutoff)[0]:
                j = i + 1 + int(offset)
                same_chain = refs[i].chain_id == refs[j].chain_id
                if same_chain and j - i < MIN_SEQUENCE_SEPARATION:
                    continue
                distance = round(float(distances[offset]), 2)
                contacts.append(Contact(i=i, j=j, distance_angstrom=distance))

    return ContactMapResult(cutoff_angstrom=cutoff, residues=refs, contacts=contacts)
