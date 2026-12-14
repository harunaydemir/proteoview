"""RCSB istemcisi ve gomulu 1CRN ornegi icin birim testler."""

from pathlib import Path

import httpx
import pytest

from src.errors import (
    InvalidPdbIdError,
    PdbNotFoundError,
    UpstreamUnavailableError,
)
from src.services.pdb_parser import parse_pdb_text
from src.services.rcsb_client import (
    fetch_pdb_from_rcsb,
    normalize_and_validate_pdb_id,
)
from tests.helpers import build_synthetic_pdb


def test_validate_pdb_id_accepts_valid_and_rejects_invalid() -> None:
    """Gecerli PDB ID'lerin buyuk harfe cevrildigini, gecersizlerin reddedildigini dogrular."""
    assert normalize_and_validate_pdb_id(" 1crn ") == "1CRN"
    assert normalize_and_validate_pdb_id("9TST") == "9TST"

    for bad_id in ["", "ABC", "12345", "A123", "../1", "1CR;"]:
        with pytest.raises(InvalidPdbIdError):
            normalize_and_validate_pdb_id(bad_id)


def test_fetch_pdb_from_rcsb_success() -> None:
    """MockTransport ile basarili RCSB indirmesini dogrular."""
    expected_pdb = build_synthetic_pdb(sequence="ACDEFG")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/1UBQ.pdb")
        return httpx.Response(200, text=expected_pdb)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    pdb_id, text = fetch_pdb_from_rcsb("1ubq", client=client)

    assert pdb_id == "1UBQ"
    assert text == expected_pdb


def test_fetch_pdb_from_rcsb_not_found_and_upstream_error() -> None:
    """404 ve 500/ag hatalarinin dogru alan istisnalarina donustugunu dogrular."""

    def not_found_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    client_404 = httpx.Client(transport=httpx.MockTransport(not_found_handler))
    with pytest.raises(PdbNotFoundError):
        fetch_pdb_from_rcsb("9ZZZ", client=client_404)

    def server_err_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    client_503 = httpx.Client(transport=httpx.MockTransport(server_err_handler))
    with pytest.raises(UpstreamUnavailableError):
        fetch_pdb_from_rcsb("1CRN", client=client_503)


def test_embedded_1crn_sample_parses_46_residues() -> None:
    """Gomulu 1CRN.pdb dosyasinin 46 kalinti ve 1 zincir olarak ayristirildigini dogrular."""
    sample_path = Path("src/data/samples/1CRN.pdb")
    assert sample_path.exists()

    parsed = parse_pdb_text(sample_path.read_text(encoding="utf-8"), structure_id="1CRN")
    assert parsed.n_chains == 1
    assert parsed.n_residues == 46
    assert parsed.skipped_residues == 0
