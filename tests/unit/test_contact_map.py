"""contact_map servisi için birim testleri."""

import pytest

from src.errors import ChainNotFoundError, InvalidParameterError
from src.services.contact_map import compute_contact_map
from src.services.pdb_parser import parse_pdb
from tests.helpers import make_pdb


def _structure(chains: dict[str, str]):  # noqa: ANN202
    return parse_pdb(make_pdb(chains)).structure


def test_contacts_follow_helix_geometry() -> None:
    result = compute_contact_map(_structure({"A": "ACDEFGHIKLMN"}), cutoff=8.0)

    # Sarmalda i→i+3 (~5.1 Å) ve i→i+4 (~6.2 Å) temas eder; i→i+5 (~8.7 Å) etmez.
    assert len(result.residues) == 12
    assert len(result.contacts) == 9 + 8
    assert all(c.i < c.j for c in result.contacts)
    assert all(c.distance_angstrom <= 8.0 for c in result.contacts)
    assert all(c.j - c.i >= 3 for c in result.contacts)


def test_smaller_cutoff_gives_fewer_contacts() -> None:
    structure = _structure({"A": "ACDEFGHIKLMN"})

    narrow = compute_contact_map(structure, cutoff=5.5)
    wide = compute_contact_map(structure, cutoff=8.0)

    assert len(narrow.contacts) == 9
    assert len(narrow.contacts) < len(wide.contacts)


def test_chain_filter_and_cross_chain_contacts() -> None:
    structure = _structure({"A": "ACDEF", "B": "GHIKL"})

    only_a = compute_contact_map(structure, cutoff=8.0, chain_id="A")
    both = compute_contact_map(structure, cutoff=8.0)

    assert len(only_a.residues) == 5
    assert len(only_a.contacts) == 3
    cross = [c for c in both.contacts if both.residues[c.i].chain_id != both.residues[c.j].chain_id]
    assert len(cross) == 25
    assert len(both.contacts) == 31


@pytest.mark.parametrize("cutoff", [3.9, 15.1, 0, -1])
def test_cutoff_out_of_range_raises(cutoff: float) -> None:
    with pytest.raises(InvalidParameterError):
        compute_contact_map(_structure({"A": "ACDEF"}), cutoff=cutoff)


def test_unknown_chain_raises() -> None:
    with pytest.raises(ChainNotFoundError):
        compute_contact_map(_structure({"A": "ACDEF"}), chain_id="Z")


def test_more_than_3000_residues_raises_invalid_parameter() -> None:
    structure = _structure({"A": "A" * 3001})

    with pytest.raises(InvalidParameterError, match="çok büyük"):
        compute_contact_map(structure)
