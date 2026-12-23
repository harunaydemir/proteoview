"""Yapı API'si için entegrasyon testleri (bellek içi DB, RCSB mock'lu)."""

import pytest
from fastapi.testclient import TestClient

from src.config import Settings
from src.errors import PdbNotFoundError
from tests.helpers import make_pdb


def _upload(client: TestClient, text: str, filename: str = "mini.pdb"):  # noqa: ANN202
    return client.post("/api/structures/upload", files={"file": (filename, text, "text/plain")})


def test_list_contains_embedded_sample_and_sets_session_cookie(client: TestClient) -> None:
    response = client.get("/api/structures")

    assert response.status_code == 200
    items = response.json()
    assert len(items) == 1
    assert items[0]["pdb_id"] == "1CRN"
    assert items[0]["read_only"] is True
    assert client.cookies.get("pv_session")


def test_get_detail_and_pdb_text(client: TestClient) -> None:
    structure_id = client.get("/api/structures").json()[0]["id"]

    detail = client.get(f"/api/structures/{structure_id}")
    pdb = client.get(f"/api/structures/{structure_id}/pdb")

    assert detail.status_code == 200
    assert detail.json()["chains"][0]["chain_id"] == "A"
    assert detail.json()["n_residues"] == 46
    assert pdb.status_code == 200
    assert "ATOM  " in pdb.text


def test_upload_valid_pdb_then_duplicate_returns_existing(client: TestClient) -> None:
    text = make_pdb({"A": "ACDEF"})

    first = _upload(client, text)
    second = _upload(client, text)

    assert first.status_code == 201
    assert first.json()["source"] == "upload"
    assert first.json()["name"] == "mini.pdb"
    assert first.json()["read_only"] is False
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert len(client.get("/api/structures").json()) == 2


def test_upload_invalid_file_returns_422(client: TestClient) -> None:
    response = _upload(client, "bu bir pdb degil\n", "bad.pdb")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_PDB_FILE"


def test_upload_too_large_returns_413(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "src.routers.structures.get_settings",
        lambda: Settings(_env_file=None, max_upload_mb=0),
    )

    response = _upload(client, make_pdb({"A": "ACDEF"}))

    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "FILE_TOO_LARGE"


def test_add_from_rcsb_then_existing_id_does_not_refetch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def fake_fetch(pdb_id: str, **kwargs: object) -> str:
        calls.append(pdb_id)
        return make_pdb({"A": "ACDEFGHIKL"})

    monkeypatch.setattr("src.routers.structures.fetch_pdb", fake_fetch)

    first = client.post("/api/structures", json={"pdb_id": "1abc"})
    second = client.post("/api/structures", json={"pdb_id": "1ABC"})

    assert first.status_code == 201
    assert first.json()["pdb_id"] == "1ABC"
    assert first.json()["source"] == "rcsb"
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert calls == ["1ABC"]


def test_add_from_rcsb_rejects_content_over_limit(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "src.routers.structures.get_settings",
        lambda: Settings(_env_file=None, max_upload_mb=0),
    )
    monkeypatch.setattr(
        "src.routers.structures.fetch_pdb", lambda pdb_id, **kwargs: make_pdb({"A": "ACDE"})
    )

    response = client.post("/api/structures", json={"pdb_id": "2xyz"})

    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "FILE_TOO_LARGE"


def test_add_from_rcsb_same_content_as_uploaded_file_returns_existing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = make_pdb({"A": "ACDE"})
    uploaded = _upload(client, text)
    monkeypatch.setattr("src.routers.structures.fetch_pdb", lambda pdb_id, **kwargs: text)

    response = client.post("/api/structures", json={"pdb_id": "2xyz"})

    assert uploaded.status_code == 201
    assert response.status_code == 200
    assert response.json()["id"] == uploaded.json()["id"]


def test_embedded_sample_is_returned_without_network(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def must_not_be_called(pdb_id: str, **kwargs: object) -> str:
        raise AssertionError("Gömülü örnek için ağa çıkılmamalı")

    monkeypatch.setattr("src.routers.structures.fetch_pdb", must_not_be_called)

    response = client.post("/api/structures", json={"pdb_id": "1crn"})

    assert response.status_code == 200
    assert response.json()["source"] == "sample"


def test_invalid_pdb_id_returns_422(client: TestClient) -> None:
    response = client.post("/api/structures", json={"pdb_id": "XX"})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_PDB_ID"


def test_rcsb_not_found_returns_404(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def not_found(pdb_id: str, **kwargs: object) -> str:
        raise PdbNotFoundError("bulunamadı")

    monkeypatch.setattr("src.routers.structures.fetch_pdb", not_found)

    response = client.post("/api/structures", json={"pdb_id": "9ZZZ"})

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "PDB_NOT_FOUND"


def test_missing_body_returns_validation_error(client: TestClient) -> None:
    response = client.post("/api/structures", json={})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "VALIDATION_ERROR"


def test_delete_own_structure_and_protect_sample(client: TestClient) -> None:
    sample_id = client.get("/api/structures").json()[0]["id"]
    own_id = _upload(client, make_pdb({"A": "ACDEF"})).json()["id"]

    assert client.delete(f"/api/structures/{own_id}").status_code == 204
    gone = client.get(f"/api/structures/{own_id}")
    assert gone.status_code == 404
    assert gone.json()["detail"]["code"] == "STRUCTURE_NOT_FOUND"

    protected = client.delete(f"/api/structures/{sample_id}")
    assert protected.status_code == 403
    assert protected.json()["detail"]["code"] == "READ_ONLY_STRUCTURE"


def test_sessions_are_isolated(client: TestClient) -> None:
    own_id = _upload(client, make_pdb({"A": "ACDEF"})).json()["id"]
    other = TestClient(client.app)  # ayrı çerez kabı = başka anonim kullanıcı

    assert other.get(f"/api/structures/{own_id}").status_code == 404
    assert [s["pdb_id"] for s in other.get("/api/structures").json()] == ["1CRN"]


def test_samples_endpoint_lists_embedded_crambin(client: TestClient) -> None:
    response = client.get("/api/samples")

    assert response.status_code == 200
    by_id = {s["pdb_id"]: s for s in response.json()}
    assert by_id["1CRN"]["embedded"] is True
    assert by_id["1UBQ"]["embedded"] is False
