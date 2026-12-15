"""Alan hata sınıflarının durum kodu ve kod eşlemesi testleri."""

import pytest

from src import errors


@pytest.mark.parametrize(
    ("error_class", "status_code", "code"),
    [
        (errors.InvalidPdbIdError, 422, "INVALID_PDB_ID"),
        (errors.PdbNotFoundError, 404, "PDB_NOT_FOUND"),
        (errors.UpstreamUnavailableError, 502, "UPSTREAM_UNAVAILABLE"),
        (errors.InvalidPdbFileError, 422, "INVALID_PDB_FILE"),
        (errors.FileTooLargeError, 413, "FILE_TOO_LARGE"),
        (errors.StructureNotFoundError, 404, "STRUCTURE_NOT_FOUND"),
        (errors.ReadOnlyStructureError, 403, "READ_ONLY_STRUCTURE"),
        (errors.ChainNotFoundError, 422, "CHAIN_NOT_FOUND"),
        (errors.InvalidParameterError, 422, "INVALID_PARAMETER"),
        (errors.SequencesNotSimilarError, 422, "SEQUENCES_NOT_SIMILAR"),
        (errors.ComparisonNotFoundError, 404, "COMPARISON_NOT_FOUND"),
    ],
)
def test_error_status_and_code(
    error_class: type[errors.ProteoViewError], status_code: int, code: str
) -> None:
    error = error_class("örnek mesaj")

    assert error.status_code == status_code
    assert error.code == code
    assert error.message == "örnek mesaj"
    assert isinstance(error, errors.ProteoViewError)
