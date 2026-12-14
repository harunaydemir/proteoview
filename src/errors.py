"""Uygulama genelinde kullanılan alan istisnaları ve hata kodları."""


class ProteoViewError(Exception):
    """Tüm alan istisnalarının temel sınıfı."""

    status_code: int = 400
    code: str = "DOMAIN_ERROR"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class InvalidPdbIdError(ProteoViewError):
    """Geçersiz PDB kimliği biçimi hatası."""

    status_code = 422
    code = "INVALID_PDB_ID"


class InvalidPdbFileError(ProteoViewError):
    """Bozuk, boş veya geçersiz PDB dosyası hatası."""

    status_code = 422
    code = "INVALID_PDB_FILE"


class FileTooLargeError(ProteoViewError):
    """Yüklenen dosyanın boyut sınırını aşması hatası."""

    status_code = 413
    code = "FILE_TOO_LARGE"


class PdbNotFoundError(ProteoViewError):
    """RCSB PDB üzerinde kayıt bulunamaması hatası."""

    status_code = 404
    code = "PDB_NOT_FOUND"


class UpstreamUnavailableError(ProteoViewError):
    """Dış servise (RCSB) erişilememesi veya zaman aşımı hatası."""

    status_code = 502
    code = "UPSTREAM_UNAVAILABLE"


class StructureNotFoundError(ProteoViewError):
    """Veritabanında yapı bulunamaması hatası."""

    status_code = 404
    code = "STRUCTURE_NOT_FOUND"


class ReadOnlyStructureError(ProteoViewError):
    """Gömülü salt-okunur örneğin silinmeye çalışılması hatası."""

    status_code = 403
    code = "READ_ONLY_STRUCTURE"


class ChainNotFoundError(ProteoViewError):
    """Yapı içinde istenen zincirin bulunamaması hatası."""

    status_code = 422
    code = "CHAIN_NOT_FOUND"


class InvalidParameterError(ProteoViewError):
    """Geçersiz sorgu veya hesaplama parametresi hatası."""

    status_code = 422
    code = "INVALID_PARAMETER"


class SequencesNotSimilarError(ProteoViewError):
    """Hizalama için dizi uzunluğu veya özdeşliğinin yetersiz kalması hatası."""

    status_code = 422
    code = "SEQUENCES_NOT_SIMILAR"


class ComparisonNotFoundError(ProteoViewError):
    """Veritabanında karşılaştırma kaydı bulunamaması hatası."""

    status_code = 404
    code = "COMPARISON_NOT_FOUND"
