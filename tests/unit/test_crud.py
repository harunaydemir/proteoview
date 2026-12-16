"""crud.py için birim testleri (bellek içi SQLite)."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src import crud
from src.models import Chain, Structure
from src.services.pdb_parser import parse_pdb
from tests.helpers import make_pdb


def _add(
    session: Session,
    text: str,
    session_id: str | None = "s1",
    source: str = "upload",
    pdb_id: str | None = None,
) -> Structure:
    return crud.create_structure(
        session,
        parsed=parse_pdb(text),
        pdb_text=text,
        session_id=session_id,
        source=source,
        pdb_id=pdb_id,
        name="test",
    )


def test_create_structure_stores_chains(session: Session) -> None:
    text = make_pdb({"A": "ACDEF", "B": "GHIKL"})

    structure = _add(session, text)

    assert structure.id is not None
    assert structure.n_chains == 2
    assert structure.n_residues == 10
    assert structure.sha256 == crud.sha256_hex(text)
    assert [c.chain_id for c in structure.chains] == ["A", "B"]
    assert structure.chains[0].sequence == "ACDEF"


def test_find_by_hash_is_scoped_to_session(session: Session) -> None:
    text = make_pdb({"A": "ACDEF"})
    structure = _add(session, text, session_id="s1")
    digest = crud.sha256_hex(text)

    found = crud.find_by_hash(session, "s1", digest)

    assert found is not None
    assert found.id == structure.id
    assert crud.find_by_hash(session, "s2", digest) is None


def test_same_content_twice_in_one_session_violates_unique(session: Session) -> None:
    text = make_pdb({"A": "ACDEF"})
    _add(session, text, session_id="s1")

    with pytest.raises(IntegrityError):
        _add(session, text, session_id="s1")
    session.rollback()


def test_list_structures_shows_samples_and_own_only(session: Session) -> None:
    sample = _add(
        session, make_pdb({"A": "ACDEF"}), session_id=None, source="sample", pdb_id="TEST"
    )
    own = _add(session, make_pdb({"A": "GHIKL"}), session_id="s1")
    other = _add(session, make_pdb({"A": "MNPQR"}), session_id="s2")

    ids_s1 = {s.id for s in crud.list_structures(session, "s1")}
    ids_s2 = {s.id for s in crud.list_structures(session, "s2")}
    ids_anonymous = {s.id for s in crud.list_structures(session, None)}

    assert ids_s1 == {sample.id, own.id}
    assert ids_s2 == {sample.id, other.id}
    assert ids_anonymous == {sample.id}


def test_get_visible_structure_hides_other_sessions(session: Session) -> None:
    sample = _add(session, make_pdb({"A": "ACDEF"}), session_id=None, source="sample")
    own = _add(session, make_pdb({"A": "GHIKL"}), session_id="s1")

    assert crud.get_visible_structure(session, own.id, "s1") is not None
    assert crud.get_visible_structure(session, own.id, "s2") is None
    assert crud.get_visible_structure(session, sample.id, "s2") is not None
    assert crud.get_visible_structure(session, 9999, "s1") is None


def test_delete_structure_removes_chains(session: Session) -> None:
    structure = _add(session, make_pdb({"A": "ACDEF", "B": "GHIKL"}))

    crud.delete_structure(session, structure)

    assert session.scalar(select(func.count()).select_from(Structure)) == 0
    assert session.scalar(select(func.count()).select_from(Chain)) == 0
