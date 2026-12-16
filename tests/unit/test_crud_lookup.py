"""crud.find_visible_by_pdb_id için birim testi."""

from sqlalchemy.orm import Session

from src import crud
from src.services.pdb_parser import parse_pdb
from tests.helpers import make_pdb


def _add(session: Session, text: str, session_id: str | None, pdb_id: str) -> int:
    structure = crud.create_structure(
        session,
        parsed=parse_pdb(text),
        pdb_text=text,
        session_id=session_id,
        source="rcsb" if session_id else "sample",
        pdb_id=pdb_id,
        name=pdb_id,
    )
    return structure.id


def test_find_visible_by_pdb_id_respects_sessions(session: Session) -> None:
    sample_id = _add(session, make_pdb({"A": "ACDEF"}), None, "1AAA")
    own_id = _add(session, make_pdb({"A": "GHIKL"}), "s1", "1BBB")

    sample = crud.find_visible_by_pdb_id(session, "s2", "1AAA")
    own = crud.find_visible_by_pdb_id(session, "s1", "1BBB")

    assert sample is not None
    assert sample.id == sample_id
    assert own is not None
    assert own.id == own_id
    assert crud.find_visible_by_pdb_id(session, "s2", "1BBB") is None
