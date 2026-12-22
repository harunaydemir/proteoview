"""sasa servisi için birim testleri."""

import math
from pathlib import Path

import pytest

from src.errors import ChainNotFoundError, InvalidParameterError
from src.services.pdb_parser import parse_pdb
from src.services.sasa import compute_sasa
from tests.helpers import make_pdb

CRAMBIN = Path(__file__).resolve().parents[2] / "src" / "data" / "samples" / "1CRN.pdb"
CARBON_RADIUS = 1.7


def _structure(text: str):  # noqa: ANN202
    return parse_pdb(text).structure


def test_crambin_values_are_non_negative_and_total_is_sum() -> None:
    result = compute_sasa(_structure(CRAMBIN.read_text()))

    assert len(result.residues) == 46
    assert all(r.sasa_angstrom2 >= 0 for r in result.residues)
    assert result.total_angstrom2 == pytest.approx(sum(r.sasa_angstrom2 for r in result.residues))
    assert result.probe_radius_angstrom == 1.4


def test_isolated_atom_matches_sphere_area() -> None:
    result = compute_sasa(_structure(make_pdb({"A": "A"})), probe_radius=1.4)

    expected = 4 * math.pi * (CARBON_RADIUS + 1.4) ** 2
    assert result.total_angstrom2 == pytest.approx(expected, abs=0.01)


def test_larger_probe_gives_larger_total_for_isolated_residue() -> None:
    structure = _structure(make_pdb({"A": "A"}))

    totals = [compute_sasa(structure, probe_radius=p).total_angstrom2 for p in (0.5, 1.4, 3.0)]

    assert totals == sorted(totals) and len(set(totals)) == 3


def test_neighbours_bury_surface() -> None:
    alone = compute_sasa(_structure(make_pdb({"A": "A"}))).total_angstrom2
    helix = compute_sasa(_structure(make_pdb({"A": "ACDEF"})))

    assert all(r.sasa_angstrom2 < alone for r in helix.residues)


def test_chain_filter_keeps_other_chains_as_occluders() -> None:
    structure = _structure(make_pdb({"A": "ACDEF", "B": "GHIKL"}))

    only_a = compute_sasa(structure, chain_id="A")
    both = compute_sasa(structure)

    assert {r.chain_id for r in only_a.residues} == {"A"}
    assert only_a.residues == [r for r in both.residues if r.chain_id == "A"]


def test_water_is_ignored() -> None:
    text = make_pdb({"A": "ACDEF"})
    water = "HETATM  999  O   HOH W   1       0.000   0.000   3.000  1.00 20.00           O\n"
    with_water = text.replace("END\n", water + "END\n")

    assert compute_sasa(_structure(with_water)) == compute_sasa(_structure(text))


@pytest.mark.parametrize("probe", [0.49, 3.01, 0, -1])
def test_probe_out_of_range_raises(probe: float) -> None:
    with pytest.raises(InvalidParameterError):
        compute_sasa(_structure(make_pdb({"A": "ACDEF"})), probe_radius=probe)


def test_unknown_chain_raises() -> None:
    with pytest.raises(ChainNotFoundError):
        compute_sasa(_structure(make_pdb({"A": "ACDEF"})), chain_id="Z")
