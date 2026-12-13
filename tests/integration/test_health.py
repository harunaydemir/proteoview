"""GET /health ve durum sayfası için entegrasyon testleri."""

from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "ProteoView"
    assert "version" in body


def test_health_is_pretty_printed() -> None:
    response = client.get("/health")

    assert "\n" in response.text


def test_index_page_is_served() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "ProteoView" in response.text


def test_unknown_route_returns_404() -> None:
    response = client.get("/bu-yol-yok")

    assert response.status_code == 404
