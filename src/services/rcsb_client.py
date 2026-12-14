"""RCSB PDB uzerinden yapi dosyasi indirme ve PDB ID dogrulama istemcisi."""

from __future__ import annotations

import re

import httpx

from src.config import get_settings
from src.errors import (
    InvalidPdbIdError,
    PdbNotFoundError,
    UpstreamUnavailableError,
)

PDB_ID_PATTERN = re.compile(r"^[0-9][A-Za-z0-9]{3}$")


def normalize_and_validate_pdb_id(pdb_id: str) -> str:
    """PDB kimligini temizler, buyuk harfe cevirir ve bicimini dogrular."""
    cleaned = (pdb_id or "").strip().upper()
    if not PDB_ID_PATTERN.match(cleaned):
        raise InvalidPdbIdError(
            f"Gecersiz PDB ID bicimi: '{pdb_id}'. 4 karakterli (orn. 1CRN) olmalidir."
        )
    return cleaned


def fetch_pdb_from_rcsb(
    pdb_id: str,
    client: httpx.Client | None = None,
) -> tuple[str, str]:
    """RCSB PDB sunucusundan ilgili yapinin ham PDB metnini indirir.

    Returns:
        (dogrulanmis_pdb_id, ham_pdb_metni) ikilisi.
    """
    valid_id = normalize_and_validate_pdb_id(pdb_id)
    settings = get_settings()
    base_url = settings.rcsb_base_url.rstrip("/")
    url = f"{base_url}/{valid_id}.pdb"

    try:
        if client is not None:
            response = client.get(url, timeout=settings.rcsb_timeout_seconds)
        else:
            with httpx.Client(timeout=settings.rcsb_timeout_seconds) as managed_client:
                response = managed_client.get(url)
    except httpx.HTTPError as exc:
        raise UpstreamUnavailableError(
            f"RCSB PDB sunucusuna erisilemedi ({valid_id}): {exc}"
        ) from exc

    if response.status_code == 404:
        raise PdbNotFoundError(f"RCSB PDB uzerinde '{valid_id}' kaydi bulunamadi.")

    if response.status_code >= 400:
        raise UpstreamUnavailableError(
            f"RCSB PDB sunucusu beklenmeyen yanit dondu: HTTP {response.status_code}"
        )

    return valid_id, response.text
