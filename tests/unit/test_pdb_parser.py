"""PDB ayrÄ±ÅŸtÄ±rÄ±cÄ± ve yapÄ±landÄ±rma servisleri iÃ§in birim testler."""

import pytest

from src.config import get_settings
from src.errors import InvalidPdbFileError
from src.services.pdb_parser import compute_sha256, parse_pdb_text
from tests.helpers import build_synthetic_pdb


def test_get_settings_defaults() -> None:
    """VarsayÄ±lan uygulama ayarlarÄ±nÄ±n doÄŸru yÃ¼klendiÄŸini doÄŸrular."""
    settings = get_settings()
    assert settings.max_upload_mb == 5
    assert settings.rcsb_timeout_seconds > 0


def test_parse_valid_synthetic_pdb() -> None:
    """GeÃ§erli bir sentetik PDB metninin doÄŸru ayrÄ±ÅŸtÄ±rÄ±ldÄ±ÄŸÄ±nÄ± doÄŸrular."""
    seq = "ACDEFGHIKLMN"
    pdb_text = build_synthetic_pdb(
        sequence=seq,
        chain_id="B",
        title="KINASE DOMAIN",
        method="X-RAY DIFFRACTION",
        resolution=2.1,
        include_water=True,
    )

    parsed = parse_pdb_text(pdb_text)

    assert parsed.n_chains == 1
    assert parsed.n_residues == len(seq)
    assert parsed.n_atoms == len(seq) * 4  # su molekÃ¼lÃ¼ hariÃ§ 4 omurga atomu
    assert parsed.skipped_residues == 0
    assert parsed.title == "kinase domain"
    assert parsed.method == "x-ray diffraction"
    assert parsed.resolution_angstrom == 2.1
    assert len(parsed.chains) == 1
    assert parsed.chains[0].chain_id == "B"
    assert parsed.chains[0].sequence == seq
    assert parsed.sha256 == compute_sha256(pdb_text)


def test_parse_skips_residues_missing_ca() -> None:
    """CÎ± atomu eksik olan kalÄ±ntÄ±larÄ±n atlandÄ±ÄŸÄ±nÄ± ve sayÄ±ldÄ±ÄŸÄ±nÄ± doÄŸrular."""
    pdb_text = build_synthetic_pdb(sequence="ACDEFG", omit_ca_indices={2, 5})

    parsed = parse_pdb_text(pdb_text)

    assert parsed.n_residues == 4
    assert parsed.skipped_residues == 2
    assert parsed.chains[0].sequence == "ADEG"


def test_parse_empty_or_invalid_pdb_raises_error() -> None:
    """BoÅŸ veya atom iÃ§ermeyen PDB metninin InvalidPdbFileError fÄ±rlattÄ±ÄŸÄ±nÄ± doÄŸrular."""
    with pytest.raises(InvalidPdbFileError):
        parse_pdb_text("")

    with pytest.raises(InvalidPdbFileError):
        parse_pdb_text("HEADER    EMPTY STRUCTURE\nEND\n")
