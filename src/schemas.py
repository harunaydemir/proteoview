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
