"""GET /health ve durum sayfası için entegrasyon testleri."""

from fastapi.testclient import TestClient

from src.main import create_app

client = TestClient(create_app("sqlite://"))


def test_health_returns_ok_with_database() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "ProteoView"
    assert body["database"] == "ok"
    assert "version" in body


def test_health_openapi_documents_success_and_failure_examples() -> None:
    operation = client.get("/openapi.json").json()["paths"]["/health"]["get"]
    responses = operation["responses"]

    assert responses["200"]["content"]["application/json"]["example"] == {
        "status": "ok",
        "service": "ProteoView",
        "version": "0.1.0",
        "database": "ok",
    }
    assert responses["503"]["content"]["application/json"]["example"] == {
        "status": "error",
        "service": "ProteoView",
        "version": "0.1.0",
        "database": "unreachable",
    }


def test_health_is_pretty_printed() -> None:
    response = client.get("/health")

    assert "\n" in response.text


def test_health_returns_503_when_database_is_unreachable() -> None:
    broken = TestClient(create_app("sqlite:////definitely/missing/dir/test.db"))

    response = broken.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "error"
    assert response.json()["database"] == "unreachable"


def test_index_page_is_served() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "ProteoView" in response.text


def test_unknown_route_returns_404() -> None:
    response = client.get("/bu-yol-yok")

    assert response.status_code == 404
