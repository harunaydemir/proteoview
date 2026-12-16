"""Hazır örnek yapı kısayolları."""

from fastapi import APIRouter

from src.schemas import SampleOut

router = APIRouter(prefix="/api", tags=["samples"])

SAMPLES: list[SampleOut] = [
    SampleOut(pdb_id="1CRN", name="Crambin (gömülü)", embedded=True),
    SampleOut(pdb_id="1UBQ", name="Ubikitin", embedded=False),
    SampleOut(pdb_id="1LYZ", name="Lizozim (tavuk yumurtası)", embedded=False),
    SampleOut(pdb_id="2LZM", name="T4 lizozim", embedded=False),
    SampleOut(pdb_id="1L63", name="T4 lizozim (sisteinsiz mutant)", embedded=False),
    SampleOut(pdb_id="4HHB", name="Hemoglobin", embedded=False),
]


@router.get("/samples", response_model=list[SampleOut])
def list_samples() -> list[SampleOut]:
    """Örnek listesi. Gömülü olanlar ağ gerektirmez, diğerleri RCSB'den yüklenir."""
    return SAMPLES
