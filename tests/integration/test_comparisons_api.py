"""Karşılaştırma API'si için entegrasyon testleri."""

import numpy as np
from fastapi.testclient import TestClient

from src.services.pdb_parser import parse_pdb
from tests.helpers import (
    DEMO_ANGLES,
    DEMO_SEQUENCE,
    make_backbone_pdb,
    rotate_translate_pdb,
)


def _upload(client: TestClient, text: str, name: str) -> int:
    response = client.post("/api/structures/upload", files={"file": (name, text, "text/plain")})
    assert response.status_code == 201
    return response.json()["id"]


def _ca_coords(pdb_text: str) -> np.ndarray:
    structure = parse_pdb(pdb_text).structure
    return np.array([residue["CA"].coord for residue in next(iter(structure))["A"]])


def _compare(client: TestClient, a: int, b: int, **extra: str):  # noqa: ANN202
    return client.post("/api/comparisons", json={"structure_a_id": a, "structure_b_id": b, **extra})


def _demo_pair(client: TestClient) -> tuple[int, int]:
    original = make_backbone_pdb(DEMO_ANGLES, DEMO_SEQUENCE)
    moved = rotate_translate_pdb(original, 40.0, (10.0, -5.0, 3.0))
    return _upload(client, original, "a.pdb"), _upload(client, moved, "b.pdb")


def test_compare_moved_copy_returns_low_rmsd_and_is_idempotent(client: TestClient) -> None:
    a, b = _demo_pair(client)

    first = _compare(client, a, b)
    second = _compare(client, a, b)

    assert first.status_code == 201
    body = first.json()
    assert body["aligned_residues"] == 16
    assert body["sequence_identity"] == 1.0
    assert body["rmsd_angstrom"] < 0.05
    assert second.status_code == 200
    assert second.json()["id"] == body["id"]
    assert len(client.get("/api/comparisons").json()) == 1
    assert client.get(f"/api/comparisons/{body['id']}").json()["id"] == body["id"]


def test_comparison_pdb_overlays_structure_b_on_a(client: TestClient) -> None:
    a, b = _demo_pair(client)
    comparison_id = _compare(client, a, b).json()["id"]

    original_a = client.get(f"/api/structures/{a}/pdb").text
    aligned_b = client.get(f"/api/comparisons/{comparison_id}/pdb")

    assert aligned_b.status_code == 200
    assert np.abs(_ca_coords(original_a) - _ca_coords(aligned_b.text)).max() < 0.05


def test_embedded_crambin_against_itself(client: TestClient) -> None:
    sample_id = client.get("/api/structures").json()[0]["id"]

    response = _compare(client, sample_id, sample_id)

    assert response.status_code == 201
    assert response.json()["aligned_residues"] == 46
    assert response.json()["rmsd_angstrom"] < 0.01


def test_unrelated_structures_return_sequences_not_similar(client: TestClient) -> None:
    sample_id = client.get("/api/structures").json()[0]["id"]
    unrelated = _upload(client, make_backbone_pdb(DEMO_ANGLES, "WY" * 8), "wy.pdb")

    response = _compare(client, sample_id, unrelated)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "SEQUENCES_NOT_SIMILAR"
    assert "özdeşlik" in response.json()["detail"]["message"]


def test_unknown_chain_returns_422(client: TestClient) -> None:
    a, b = _demo_pair(client)

    response = _compare(client, a, b, chain_a="Z")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "CHAIN_NOT_FOUND"


def test_comparing_someone_elses_structure_returns_404(client: TestClient) -> None:
    a, b = _demo_pair(client)
    other = TestClient(client.app)  # başka anonim kullanıcı

    response = _compare(other, a, b)

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "STRUCTURE_NOT_FOUND"


def test_other_session_cannot_read_comparison(client: TestClient) -> None:
    a, b = _demo_pair(client)
    comparison_id = _compare(client, a, b).json()["id"]
    other = TestClient(client.app)

    assert other.get(f"/api/comparisons/{comparison_id}").status_code == 404
    assert other.get(f"/api/comparisons/{comparison_id}/pdb").status_code == 404
    assert other.get("/api/comparisons").json() == []


def test_unknown_comparison_returns_404(client: TestClient) -> None:
    response = client.get("/api/comparisons/9999")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "COMPARISON_NOT_FOUND"


def test_deleting_a_structure_removes_its_comparisons(client: TestClient) -> None:
    a, b = _demo_pair(client)
    comparison_id = _compare(client, a, b).json()["id"]

    assert client.delete(f"/api/structures/{b}").status_code == 204

    assert client.get(f"/api/comparisons/{comparison_id}").status_code == 404
