"""Web arayüzünün (HTML, JS, CSS) sunulması için testler."""

from fastapi.testclient import TestClient


def test_index_contains_app_shell(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    for expected in ('id="viewer"', 'id="rama-plot"', 'id="contact-plot"', "/static/js/app.js"):
        assert expected in response.text


def test_static_assets_are_served(client: TestClient) -> None:
    script = client.get("/static/js/app.js")
    stylesheet = client.get("/static/css/app.css")

    assert script.status_code == 200
    assert "javascript" in script.headers["content-type"]
    assert "/api/structures" in script.text
    assert stylesheet.status_code == 200
    assert "css" in stylesheet.headers["content-type"]


def test_unknown_static_file_returns_404(client: TestClient) -> None:
    assert client.get("/static/yok.js").status_code == 404
