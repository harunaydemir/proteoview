"""RCSB PDB'den yapı dosyası indirme istemcisi.

Saf servis katmanı: FastAPI veya veritabanına bağımlı değildir. Test edilebilmesi için
isteğe bağlı bir httpx.Client alır (testlerde MockTransport ile ağa çıkılmaz).
"""

import re

import httpx

from src.errors import InvalidPdbIdError, PdbNotFoundError, UpstreamUnavailableError

PDB_ID_PATTERN = re.compile(r"[0-9][A-Za-z0-9]{3}")


def normalize_pdb_id(pdb_id: str) -> str:
    """PDB ID'yi doğrular (SSRF/enjeksiyon önlemi) ve büyük harfe çevirir."""
    candidate = pdb_id.strip()
    if not PDB_ID_PATTERN.fullmatch(candidate):
        raise InvalidPdbIdError(
            "Geçersiz PDB ID. ID 4 karakter olmalı ve bir rakamla başlamalıdır (ör. 1UBQ)."
        )
    return candidate.upper()


def fetch_pdb(
    pdb_id: str,
    *,
    base_url: str,
    timeout: float,
    client: httpx.Client | None = None,
) -> str:
    """Yapının PDB metnini RCSB'den indirir."""
    normalized = normalize_pdb_id(pdb_id)
    url = f"{base_url.rstrip('/')}/{normalized}.pdb"
    try:
        if client is None:
            with httpx.Client(timeout=timeout, follow_redirects=True) as http_client:
                response = http_client.get(url)
        else:
            response = client.get(url)
    except httpx.HTTPError as exc:
        raise UpstreamUnavailableError(
            "RCSB PDB'ye ulaşılamadı. Lütfen biraz sonra tekrar deneyin."
        ) from exc

    if response.status_code == 404:
        raise PdbNotFoundError(f"'{normalized}' RCSB PDB'de PDB biçiminde bulunamadı.")
    if response.status_code >= 400:
        raise UpstreamUnavailableError(
            f"RCSB PDB beklenmeyen bir yanıt verdi (HTTP {response.status_code})."
        )
    return response.text
