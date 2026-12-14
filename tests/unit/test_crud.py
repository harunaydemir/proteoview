"""Veritabani tohumlama ve CRUD islemleri icin birim testler."""

import pytest
from sqlalchemy.orm import Session, sessionmaker

from src.crud import (
    create_comparison,
    create_or_get_structure,
    delete_structure_for_session,
    get_cached_analysis,
    get_comparison_for_session,
    get_structure_for_session,
    list_comparisons_for_session,
    list_structures_for_session,
    save_analysis_cache,
)
from src.db import create_db_engine, init_db
from src.errors import ReadOnlyStructureError, StructureNotFoundError
from src.services.pdb_parser import parse_pdb_text
from tests.helpers import build_synthetic_pdb


@pytest.fixture()
def db_session() -> Session:
    """Her test icin izole bellek ici SQLite oturumu olusturur."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    session_factory = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    with session_factory() as session:
        yield session


def test_init_db_seeds_1crn_idempotently(db_session: Session) -> None:
    """init_db cagrilarinin gomulu 1CRN ornegini yalnizca bir kez ekledigini dogrular."""
    init_db(db_session.get_bind())
    structures = list_structures_for_session(db_session, "sess-1")
    samples = [s for s in structures if s.pdb_id == "1CRN"]

    assert len(samples) == 1
    assert samples[0].session_id is None
    assert samples[0].n_residues == 46


def test_session_isolation_and_read_only_sample(db_session: Session) -> None:
    """Oturumlar arasi veri ayrimini ve gomulu ornegin silinemedigini dogrular."""
    parsed = parse_pdb_text(build_synthetic_pdb(sequence="ACDEFGHIKLMN"))
    created, is_new = create_or_get_structure(
        db_session,
        session_id="sess-A",
        source="upload",
        name="test_protein.pdb",
        parsed=parsed,
    )
    assert is_new is True

    # Ayni oturum ayni icerigi yuklerse tekrar eklenmez
    same, is_new_again = create_or_get_structure(
        db_session,
        session_id="sess-A",
        source="upload",
        name="test_protein.pdb",
        parsed=parsed,
    )
    assert is_new_again is False
    assert same.id == created.id

    # Farkli oturum bu yapiyi goremez
    with pytest.raises(StructureNotFoundError):
        get_structure_for_session(db_session, created.id, "sess-B")

    # Gomulu 1CRN ornegi silinemez
    sample = list_structures_for_session(db_session, "sess-A")[0]
    with pytest.raises(ReadOnlyStructureError):
        delete_structure_for_session(db_session, sample.id, "sess-A")

    # Kullanicinin kendi yapisi silinebilir
    delete_structure_for_session(db_session, created.id, "sess-A")
    with pytest.raises(StructureNotFoundError):
        get_structure_for_session(db_session, created.id, "sess-A")


def test_analysis_cache_and_comparisons(db_session: Session) -> None:
    """Analiz onbellegi ve karsilastirma kayitlarini dogrular."""
    sample = list_structures_for_session(db_session, "sess-A")[0]
    params = {"cutoff": 8.0, "chain": "A"}
    payload = {"contacts": [{"i": 1, "j": 5, "distance_angstrom": 5.4}]}

    assert get_cached_analysis(db_session, sample.id, "contact_map", params) is None
    save_analysis_cache(db_session, sample.id, "contact_map", params, payload)
    assert get_cached_analysis(db_session, sample.id, "contact_map", params) == payload

    comp = create_comparison(
        db_session,
        structure_a_id=sample.id,
        structure_b_id=sample.id,
        chain_a="A",
        chain_b="A",
        aligned_residues=46,
        sequence_identity=1.0,
        rmsd_angstrom=0.0,
        rotation_matrix=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        translation_vector=[0.0, 0.0, 0.0],
    )
    fetched = get_comparison_for_session(db_session, comp.id, "sess-A")
    assert fetched.rmsd_angstrom == 0.0
    assert len(list_comparisons_for_session(db_session, "sess-A")) == 1
