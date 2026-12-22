"""Analiz uç noktaları (Ramachandran, temas haritası) için entegrasyon testleri."""

from fastapi.testclient import TestClient

from tests.helpers import make_pdb


def _sample_id(client: TestClient) -> int:
    return client.get("/api/structures").json()[0]["id"]


def test_ramachandran_for_embedded_crambin(client: TestClient) -> None:
    response = client.get(f"/api/structures/{_sample_id(client)}/ramachandran")

    assert response.status_code == 200
    body = response.json()
    summary = body["summary"]
    assert summary["total"] == len(body["points"])
    assert summary["favored"] + summary["allowed"] + summary["outlier"] == summary["total"]
    assert {p["region"] for p in body["points"]} <= {"favored", "allowed", "outlier"}
    assert {r["label"] for r in body["regions"]} == {"favored", "allowed"}


def test_ramachandran_unknown_chain_returns_422(client: TestClient) -> None:
    response = client.get(f"/api/structures/{_sample_id(client)}/ramachandran?chain=Z")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "CHAIN_NOT_FOUND"


def test_ramachandran_ca_only_upload_returns_empty_points(client: TestClient) -> None:
    text = make_pdb({"A": "ACDEFGHIKL"})
    uploaded = client.post(
        "/api/structures/upload", files={"file": ("ca.pdb", text, "text/plain")}
    ).json()

    response = client.get(f"/api/structures/{uploaded['id']}/ramachandran")

    assert response.status_code == 200
    assert response.json()["summary"]["total"] == 0
    assert response.json()["summary"]["skipped_residues"] == 10


def test_contact_map_for_embedded_crambin(client: TestClient) -> None:
    response = client.get(f"/api/structures/{_sample_id(client)}/contact-map")

    assert response.status_code == 200
    body = response.json()
    assert body["n_residues"] == 46
    assert body["cutoff_angstrom"] == 8.0
    assert len(body["contacts"]) > 0
    assert all(c["i"] < c["j"] and c["distance_angstrom"] <= 8.0 for c in body["contacts"])


def test_contact_map_cutoff_changes_result(client: TestClient) -> None:
    structure_id = _sample_id(client)

    narrow = client.get(f"/api/structures/{structure_id}/contact-map?cutoff=5").json()
    wide = client.get(f"/api/structures/{structure_id}/contact-map?cutoff=10").json()

    assert len(narrow["contacts"]) < len(wide["contacts"])


def test_contact_map_invalid_cutoff_returns_422(client: TestClient) -> None:
    response = client.get(f"/api/structures/{_sample_id(client)}/contact-map?cutoff=2")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_PARAMETER"


def test_contact_map_non_numeric_cutoff_returns_validation_error(client: TestClient) -> None:
    response = client.get(f"/api/structures/{_sample_id(client)}/contact-map?cutoff=abc")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "VALIDATION_ERROR"


def test_analysis_of_unknown_structure_returns_404(client: TestClient) -> None:
    response = client.get("/api/structures/9999/ramachandran")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "STRUCTURE_NOT_FOUND"


def test_sasa_for_embedded_crambin(client: TestClient) -> None:
    response = client.get(f"/api/structures/{_sample_id(client)}/sasa")

    assert response.status_code == 200
    body = response.json()
    assert body["probe_radius_angstrom"] == 1.4
    assert body["chain"] is None
    assert len(body["residues"]) == 46
    assert all(r["sasa_angstrom2"] >= 0 for r in body["residues"])
    total = sum(r["sasa_angstrom2"] for r in body["residues"])
    assert abs(body["total_angstrom2"] - total) < 0.01
    assert set(body["residues"][0]) == {
        "chain_id",
        "res_seq",
        "icode",
        "res_name",
        "sasa_angstrom2",
    }


def test_sasa_with_chain_and_probe(client: TestClient) -> None:
    structure_id = _sample_id(client)

    default = client.get(f"/api/structures/{structure_id}/sasa?chain=A").json()
    wide = client.get(f"/api/structures/{structure_id}/sasa?chain=A&probe=3.0").json()

    assert default["chain"] == "A" and len(default["residues"]) == 46
    assert wide["probe_radius_angstrom"] == 3.0
    assert wide["total_angstrom2"] != default["total_angstrom2"]


def test_sasa_probe_out_of_range_returns_422(client: TestClient) -> None:
    response = client.get(f"/api/structures/{_sample_id(client)}/sasa?probe=10")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_PARAMETER"


def test_sasa_unknown_chain_returns_422(client: TestClient) -> None:
    response = client.get(f"/api/structures/{_sample_id(client)}/sasa?chain=Z")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "CHAIN_NOT_FOUND"


def test_sasa_of_unknown_structure_returns_404(client: TestClient) -> None:
    response = client.get("/api/structures/9999/sasa")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "STRUCTURE_NOT_FOUND"
