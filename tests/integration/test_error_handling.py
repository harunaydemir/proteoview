"""Alan hatalarının HTTP yanıtına çevrilmesi için entegrasyon testi."""

from fastapi.testclient import TestClient

from src.errors import InvalidPdbFileError, SequencesNotSimilarError
from src.main import create_app


def test_domain_error_is_converted_to_json_detail() -> None:
    app = create_app()

    @app.get("/boom")
    def boom() -> None:
        raise InvalidPdbFileError("Bozuk dosya.")

    response = TestClient(app).get("/boom")

    expected = {"detail": {"code": "INVALID_PDB_FILE", "message": "Bozuk dosya."}}
    assert response.status_code == 422
    assert response.json() == expected


def test_error_status_code_follows_error_class() -> None:
    app = create_app()

    @app.get("/not-similar")
    def not_similar() -> None:
        raise SequencesNotSimilarError("Yeterli benzerlik yok.")

    response = TestClient(app).get("/not-similar")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "SEQUENCES_NOT_SIMILAR"
