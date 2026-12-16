"""FastAPI bağımlılıkları: veritabanı oturumu ve anonim kullanıcı oturumu (çerez)."""

import re
import secrets
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from src import crud
from src.config import get_settings
from src.errors import StructureNotFoundError
from src.models import Structure

SESSION_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{16,64}")
SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 30


def get_db(request: Request) -> Iterator[Session]:
    """İstek başına bir veritabanı oturumu açar ve kapatır."""
    with request.app.state.db.session_factory() as session:
        yield session


def get_session_id(request: Request, response: Response) -> str:
    """Çerezdeki anonim oturum kimliğini döndürür; yoksa veya geçersizse yenisini üretir."""
    settings = get_settings()
    name = settings.session_cookie_name
    session_id = request.cookies.get(name)
    if session_id is None or not SESSION_ID_PATTERN.fullmatch(session_id):
        session_id = secrets.token_urlsafe(24)
        response.set_cookie(
            key=name,
            value=session_id,
            max_age=SESSION_MAX_AGE_SECONDS,
            httponly=True,
            samesite="lax",
            secure=settings.app_env == "production",
        )
    return session_id


DbSession = Annotated[Session, Depends(get_db)]
SessionId = Annotated[str, Depends(get_session_id)]


def get_structure_or_404(db: Session, structure_id: int, session_id: str) -> Structure:
    """Oturumun görebildiği yapıyı döndürür; yoksa StructureNotFoundError fırlatır."""
    structure = crud.get_visible_structure(db, structure_id, session_id)
    if structure is None:
        raise StructureNotFoundError(f"{structure_id} numaralı yapı bulunamadı.")
    return structure
