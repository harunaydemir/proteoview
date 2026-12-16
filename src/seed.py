"""Gömülü örnek yapıların (src/data/samples/*.pdb) veritabanına tohumlanması."""

from pathlib import Path

from sqlalchemy.orm import Session

from src import crud
from src.services.pdb_parser import parse_pdb

SAMPLES_DIR = Path(__file__).parent / "data" / "samples"


def seed_samples(session: Session) -> int:
    """Eksik örnekleri ekler (idempotent). Yeni eklenen örnek sayısını döndürür."""
    created = 0
    for path in sorted(SAMPLES_DIR.glob("*.pdb")):
        pdb_id = path.stem.upper()
        if crud.find_sample_by_pdb_id(session, pdb_id) is not None:
            continue
        text = path.read_text(encoding="utf-8")
        crud.create_structure(
            session,
            parsed=parse_pdb(text),
            pdb_text=text,
            session_id=None,
            source="sample",
            pdb_id=pdb_id,
            name=pdb_id,
        )
        created += 1
    return created
