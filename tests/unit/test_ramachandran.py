"""ramachandran servisi için birim testleri."""

from pathlib import Path

import pytest

from src.errors import ChainNotFoundError
from src.services.pdb_parser import parse_pdb
from src.services.ramachandran import classify, compute_ramachandran
from tests.helpers import make_backbone_pdb, make_pdb

SAMPLE_1CRN = Path(__file__).resolve().parents[2] / "src" / "data" / "samples" / "1CRN.pdb"


def _angle_difference(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def test_computed_angles_match_constructed_geometry() -> None:
    angles = [(0, 0), (-57, -47), (-120, 130), (-75, 145), (60, 45), (-90, 0), (-60, -30), (0, 0)]
    structure = parse_pdb(make_backbone_pdb(angles)).structure

    result = compute_ramachandran(structure)

    assert len(result.points) == 6  # ilk ve son kalıntıda φ/ψ tanımsız
    for point, (phi, psi) in zip(result.points, angles[1:-1], strict=True):
        assert _angle_difference(point.phi_deg, phi) < 0.5
        assert _angle_difference(point.psi_deg, psi) < 0.5


def test_alpha_helix_is_classified_favored() -> None:
    angles = [(-57, -47)] * 10
    structure = parse_pdb(make_backbone_pdb(angles)).structure

    result = compute_ramachandran(structure)

    assert result.favored == 8
    assert result.allowed == 0
    assert result.outlier == 0
    assert result.skipped_residues == 2


@pytest.mark.parametrize(
    ("phi", "psi", "res_name", "expected"),
    [
        (-57, -47, "ALA", "favored"),
        (-120, 130, "ALA", "favored"),
        (-75, 145, "ALA", "favored"),
        (-90, 0, "ALA", "allowed"),
        (60, 45, "ALA", "allowed"),
        (60, -120, "ALA", "outlier"),
        (60, -120, "GLY", "allowed"),
    ],
)
def test_classify(phi: float, psi: float, res_name: str, expected: str) -> None:
    assert classify(phi, psi, res_name) == expected


def test_missing_backbone_atom_reduces_points() -> None:
    angles = [(-57, -47)] * 8
    lines = make_backbone_pdb(angles).splitlines()
    # 4. kalıntının C atomunu sil
    lines = [ln for ln in lines if not (ln[12:16] == " C  " and ln[22:26] == "   4")]
    structure = parse_pdb("\n".join(lines) + "\n").structure

    result = compute_ramachandran(structure)

    assert len(result.points) == 3
    assert result.skipped_residues == 5


def test_broken_peptide_bond_skips_ramachandran_point() -> None:
    lines = make_backbone_pdb([(-57, -47)] * 8).splitlines()
    for index, line in enumerate(lines):
        if line[12:16] == " N  " and line[22:26] == "   4":
            lines[index] = f"{line[:30]}{999.0:8.3f}{line[38:]}"
            break

    result = compute_ramachandran(parse_pdb("\n".join(lines) + "\n").structure)

    assert len(result.points) == 4
    assert result.skipped_residues == 4


def test_ca_only_structure_has_no_points() -> None:
    structure = parse_pdb(make_pdb({"A": "ACDEFGHIKL"})).structure

    result = compute_ramachandran(structure)

    assert result.points == []
    assert result.skipped_residues == 10


def test_unknown_chain_raises() -> None:
    structure = parse_pdb(make_backbone_pdb([(-57, -47)] * 5)).structure

    with pytest.raises(ChainNotFoundError):
        compute_ramachandran(structure, chain_id="Z")


def test_real_crambin() -> None:
    assert SAMPLE_1CRN.exists(), "src/data/samples/1CRN.pdb eksik"
    structure = parse_pdb(SAMPLE_1CRN.read_text(encoding="utf-8")).structure

    result = compute_ramachandran(structure, chain_id="A")

    assert 40 <= len(result.points) <= 44
    assert result.favored + result.allowed + result.outlier == len(result.points)
    assert result.favored > result.outlier
