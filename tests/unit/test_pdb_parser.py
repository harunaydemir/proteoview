"""pdb_parser servisi için birim testleri."""

from pathlib import Path

import pytest

from src.errors import InvalidPdbFileError
from src.services.pdb_parser import parse_pdb
from tests.helpers import make_pdb

SAMPLE_1CRN = Path(__file__).resolve().parents[2] / "src" / "data" / "samples" / "1CRN.pdb"


def test_parse_single_chain() -> None:
    parsed = parse_pdb(make_pdb({"A": "ACDEFGHIKL"}))

    assert len(parsed.chains) == 1
    assert parsed.chains[0].chain_id == "A"
    assert parsed.chains[0].sequence == "ACDEFGHIKL"
    assert parsed.n_residues == 10
    assert parsed.n_atoms == 10
    assert parsed.skipped_residues == 0


def test_parse_multiple_chains() -> None:
    parsed = parse_pdb(make_pdb({"A": "ACDEF", "B": "GHIKL"}))

    assert [c.chain_id for c in parsed.chains] == ["A", "B"]
    assert parsed.n_residues == 10


def test_residue_without_ca_is_counted_as_skipped() -> None:
    lines = make_pdb({"A": "ACDEF"}).splitlines()
    # 3. kalıntının tek atomunu Cα yerine N yap: kalıntı var ama Cα'sı yok
    lines[2] = lines[2].replace("  CA ", "  N  ")

    parsed = parse_pdb("\n".join(lines) + "\n")

    assert parsed.n_residues == 4
    assert parsed.skipped_residues == 1


def test_hetero_residues_are_ignored() -> None:
    lines = make_pdb({"A": "ACDEF"}).splitlines()
    lines[1] = lines[1].replace("ATOM  ", "HETATM", 1)

    parsed = parse_pdb("\n".join(lines) + "\n")

    assert parsed.n_residues == 4


def test_empty_text_raises_invalid_pdb_file() -> None:
    with pytest.raises(InvalidPdbFileError):
        parse_pdb("   \n")


def test_garbage_text_raises_invalid_pdb_file() -> None:
    with pytest.raises(InvalidPdbFileError):
        parse_pdb("bu bir pdb dosyası değil\nlorem ipsum dolor sit amet\n")


def test_water_and_ligand_only_file_raises_invalid_pdb_file() -> None:
    water_and_ligand = make_pdb({"A": "ACDE"}).replace("ATOM  ", "HETATM").replace("ALA", "HOH")

    with pytest.raises(InvalidPdbFileError, match="amino asit zinciri"):
        parse_pdb(water_and_ligand)


def test_real_sample_1crn() -> None:
    assert SAMPLE_1CRN.exists(), "src/data/samples/1CRN.pdb dosyası eksik (RCSB'den indirin)."

    parsed = parse_pdb(SAMPLE_1CRN.read_text(encoding="utf-8"))

    assert len(parsed.chains) == 1
    assert parsed.chains[0].chain_id == "A"
    assert parsed.chains[0].n_residues == 46
    assert parsed.chains[0].sequence.startswith("TTCCPSIVAR")
