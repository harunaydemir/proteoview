"""API istek/yanıt şemaları (Pydantic)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PdbIdRequest(BaseModel):
    pdb_id: str = Field(min_length=1, max_length=16, description="Örn. 1UBQ")


class ChainOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chain_id: str
    n_residues: int
    sequence: str


class StructureSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    pdb_id: str | None
    name: str
    title: str
    method: str
    resolution_angstrom: float | None
    n_chains: int
    n_residues: int
    n_atoms: int
    read_only: bool
    created_at: datetime


class StructureDetail(StructureSummary):
    chains: list[ChainOut]


class SampleOut(BaseModel):
    pdb_id: str
    name: str
    embedded: bool


class RamachandranPointOut(BaseModel):
    chain_id: str
    res_seq: int
    icode: str
    res_name: str
    phi_deg: float
    psi_deg: float
    region: str


class RamachandranSummary(BaseModel):
    total: int
    favored: int
    allowed: int
    outlier: int
    skipped_residues: int


class RegionOut(BaseModel):
    label: str
    name: str
    phi_min: float
    phi_max: float
    psi_min: float
    psi_max: float


class RamachandranOut(BaseModel):
    structure_id: int
    chain: str | None
    summary: RamachandranSummary
    points: list[RamachandranPointOut]
    regions: list[RegionOut]


class ContactResidueOut(BaseModel):
    index: int
    chain_id: str
    res_seq: int
    icode: str
    res_name: str


class ContactOut(BaseModel):
    i: int
    j: int
    distance_angstrom: float


class ContactMapOut(BaseModel):
    structure_id: int
    chain: str | None
    cutoff_angstrom: float
    n_residues: int
    residues: list[ContactResidueOut]
    contacts: list[ContactOut]


class SasaResidueOut(BaseModel):
    chain_id: str
    res_seq: int
    icode: str
    res_name: str
    sasa_angstrom2: float


class SasaOut(BaseModel):
    structure_id: int
    chain: str | None
    probe_radius_angstrom: float
    total_angstrom2: float
    residues: list[SasaResidueOut]


class ComparisonRequest(BaseModel):
    structure_a_id: int
    structure_b_id: int
    chain_a: str | None = Field(default=None, max_length=8)
    chain_b: str | None = Field(default=None, max_length=8)


class ComparisonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    structure_a_id: int
    structure_b_id: int
    chain_a: str
    chain_b: str
    aligned_residues: int
    sequence_identity: float
    rmsd_angstrom: float
    created_at: datetime
