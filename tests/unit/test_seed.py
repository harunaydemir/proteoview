"""Gömülü örnek tohumlama testleri."""

from sqlalchemy.orm import Session

from src import crud
from src.seed import seed_samples


def test_seed_inserts_1crn_once(session: Session) -> None:
    assert seed_samples(session) == 1
    assert seed_samples(session) == 0  # idempotent: ikinci çağrıda yeni kayıt yok

    sample = crud.find_sample_by_pdb_id(session, "1CRN")

    assert sample is not None
    assert sample.session_id is None
    assert sample.source == "sample"
    assert sample.n_chains == 1
    assert sample.n_residues == 46
