"""rcsb_client için birim testleri (ağa çıkılmaz; httpx.MockTransport)."""

import httpx
import pytest

from src.errors import InvalidPdbIdError, PdbNotFoundError, UpstreamUnavailableError
from src.services.rcsb_client import fetch_pdb, normalize_pdb_id

BASE_URL = "https://example.test/download"


def _client(handler) -> httpx.Client:  # noqa: ANN001
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_normalize_uppercases_valid_id() -> None:
    assert normalize_pdb_id(" 1crn ") == "1CRN"


@pytest.mark.parametrize("bad_id", ["", "abc", "12345", "ABCD", "1AB!", "../1C"])
def test_normalize_rejects_invalid_ids(bad_id: str) -> None:
    with pytest.raises(InvalidPdbIdError):
        normalize_pdb_id(bad_id)


def test_fetch_returns_text_and_uses_expected_url() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text="ATOM test")

    text = fetch_pdb("1crn", base_url=BASE_URL, timeout=5, client=_client(handler))

    assert text == "ATOM test"
    assert seen == ["https://example.test/download/1CRN.pdb"]


def test_fetch_maps_404_to_pdb_not_found() -> None:
    client = _client(lambda request: httpx.Response(404))

    with pytest.raises(PdbNotFoundError):
        fetch_pdb("9ZZZ", base_url=BASE_URL, timeout=5, client=client)


def test_fetch_maps_server_error_to_upstream_unavailable() -> None:
    client = _client(lambda request: httpx.Response(500))

    with pytest.raises(UpstreamUnavailableError):
        fetch_pdb("1CRN", base_url=BASE_URL, timeout=5, client=client)


def test_fetch_maps_network_error_to_upstream_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("bağlantı yok")

    with pytest.raises(UpstreamUnavailableError):
        fetch_pdb("1CRN", base_url=BASE_URL, timeout=5, client=_client(handler))
