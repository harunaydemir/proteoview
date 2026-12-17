"""superposition servisi için birim testleri."""

from pathlib import Path

import numpy as np
import pytest

from src.errors import ChainNotFoundError, SequencesNotSimilarError
from src.services.pdb_parser import parse_pdb
from src.services.superposition import align_sequences, apply_transform, superimpose
from tests.helpers import (
    DEMO_ANGLES,
    DEMO_SEQUENCE,
    make_backbone_pdb,
    rotate_translate_pdb,
)


def _structure(text: str):  # noqa: ANN202
    return parse_pdb(text).structure


def _ca_coords(structure) -> np.ndarray:  # noqa: ANN001
    return np.array([residue["CA"].coord for residue in next(iter(structure))["A"]])


def test_align_identical_sequences_maps_one_to_one() -> None:
    pairs = align_sequences("ACDEFGHIKL", "ACDEFGHIKL")

    assert pairs == [(i, i) for i in range(10)]


def test_align_sequences_with_deletion() -> None:
    pairs = align_sequences("ACDEFGHIKL", "ACDEFHIKL")  # G silinmiş

    assert pairs == [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (6, 5), (7, 6), (8, 7), (9, 8)]


def test_rigidly_moved_copy_gives_zero_rmsd_and_recovers_transform() -> None:
    original = make_backbone_pdb(DEMO_ANGLES, DEMO_SEQUENCE)
    moved = rotate_translate_pdb(original, 40.0, (10.0, -5.0, 3.0))
    structure_a, structure_b = _structure(original), _structure(moved)

    result = superimpose(structure_a, structure_b)

    assert result.aligned_residues == 16
    assert result.sequence_identity == 1.0
    assert result.rmsd_angstrom < 0.01
    apply_transform(structure_b, result.rotation, result.translation)
    assert np.abs(_ca_coords(structure_a) - _ca_coords(structure_b)).max() < 0.02


def test_point_mutations_lower_identity_but_keep_rmsd_low() -> None:
    mutated = list(DEMO_SEQUENCE)
    mutated[2] = "W"
    mutated[8] = "W"
    original = make_backbone_pdb(DEMO_ANGLES, DEMO_SEQUENCE)
    variant = make_backbone_pdb(DEMO_ANGLES, "".join(mutated))

    result = superimpose(_structure(original), _structure(variant))

    assert result.aligned_residues == 16
    assert result.sequence_identity == pytest.approx(14 / 16)
    assert result.rmsd_angstrom < 0.01


def test_unrelated_sequences_raise_not_similar() -> None:
    original = make_backbone_pdb(DEMO_ANGLES, DEMO_SEQUENCE)
    unrelated = make_backbone_pdb(DEMO_ANGLES, "WY" * 8)

    with pytest.raises(SequencesNotSimilarError) as error:
        superimpose(_structure(original), _structure(unrelated))

    assert "özdeşlik" in error.value.message


def test_too_few_aligned_residues_raise_not_similar() -> None:
    short = make_backbone_pdb([(0.0, 0.0)] + [(-57.0, -47.0)] * 4 + [(0.0, 0.0)], "ACDEFG")

    with pytest.raises(SequencesNotSimilarError):
        superimpose(_structure(short), _structure(short))


def test_unknown_chain_raises() -> None:
    text = make_backbone_pdb(DEMO_ANGLES, DEMO_SEQUENCE)

    with pytest.raises(ChainNotFoundError):
        superimpose(_structure(text), _structure(text), chain_a="Z")


def test_real_crambin_against_itself() -> None:
    sample = Path(__file__).resolve().parents[2] / "src" / "data" / "samples" / "1CRN.pdb"
    text = sample.read_text(encoding="utf-8")

    result = superimpose(_structure(text), _structure(text))

    assert result.aligned_residues == 46
    assert result.sequence_identity == 1.0
    assert result.rmsd_angstrom < 0.01
