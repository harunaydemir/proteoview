"""Alan (domain) istisnaları ve hata kodları.

Servisler bu istisnaları fırlatır; main.py bunları
{"detail": {"code": "...", "message": "..."}} biçimine çevirir.
"""


class ProteoViewError(Exception):
    """Tüm alan hatalarının taban sınıfı."""

    status_code: int = 500
    code: str = "INTERNAL_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidPdbIdError(ProteoViewError):
    status_code = 422
    code = "INVALID_PDB_ID"


class PdbNotFoundError(ProteoViewError):
    status_code = 404
    code = "PDB_NOT_FOUND"


class UpstreamUnavailableError(ProteoViewError):
    status_code = 502
    code = "UPSTREAM_UNAVAILABLE"


class InvalidPdbFileError(ProteoViewError):
    status_code = 422
    code = "INVALID_PDB_FILE"


class FileTooLargeError(ProteoViewError):
    status_code = 413
    code = "FILE_TOO_LARGE"


class StructureNotFoundError(ProteoViewError):
    status_code = 404
    code = "STRUCTURE_NOT_FOUND"


class ReadOnlyStructureError(ProteoViewError):
    status_code = 403
    code = "READ_ONLY_STRUCTURE"


class ChainNotFoundError(ProteoViewError):
    status_code = 422
    code = "CHAIN_NOT_FOUND"


class InvalidParameterError(ProteoViewError):
    status_code = 422
    code = "INVALID_PARAMETER"


class SequencesNotSimilarError(ProteoViewError):
    status_code = 422
    code = "SEQUENCES_NOT_SIMILAR"


class ComparisonNotFoundError(ProteoViewError):
    status_code = 404
    code = "COMPARISON_NOT_FOUND"
