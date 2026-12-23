"""ProteoView FastAPI uygulamasının giriş noktası."""

import json
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from src.config import get_settings
from src.db import Database
from src.errors import ProteoViewError
from src.routers import analysis, comparisons, samples, structures
from src.seed import seed_samples

APP_VERSION = "0.1.0"
TEMPLATES_DIR = Path(__file__).parent / "templates"
STATIC_DIR = Path(__file__).parent / "static"

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("proteoview")


class PrettyJSONResponse(Response):
    """Girintili ve Türkçe karakterleri koruyan, okunaklı JSON yanıtı."""

    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=False, indent=2).encode("utf-8")


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Açılışta tabloları oluşturur ve örnek yapıları tohumlar."""
    db: Database = application.state.db
    db.create_tables()
    try:
        with db.session_factory() as session:
            created = seed_samples(session)
        logger.info("Örnek yapılar hazır (yeni eklenen: %d)", created)
    except Exception:
        # Tohumlama başarısız olsa bile servis ayakta kalmalı (/health yanıt vermeli)
        logger.exception("Örnek yapılar tohumlanamadı; uygulama devam ediyor")
    yield
    db.dispose()


def create_app(database_url: str | None = None) -> FastAPI:
    """Uygulama fabrikası: FastAPI örneğini oluşturur ve uç noktaları kaydeder."""
    settings = get_settings()
    application = FastAPI(
        title="ProteoView",
        description="Protein 3B yapı görüntüleme ve analiz API'si",
        version=APP_VERSION,
        lifespan=lifespan,
    )
    application.state.db = Database(database_url or settings.database_url)

    @application.exception_handler(ProteoViewError)
    async def handle_domain_error(request: Request, exc: ProteoViewError) -> JSONResponse:
        """Alan hatalarını standart {"detail": {"code", "message"}} biçimine çevirir."""
        logger.warning("%s %s -> %s", request.method, request.url.path, exc.code)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": {"code": exc.code, "message": exc.message}},
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """FastAPI doğrulama hatalarını da aynı biçimde döndürür."""
        errors = exc.errors()
        where = ".".join(str(part) for part in errors[0]["loc"]) if errors else ""
        logger.warning("%s %s -> VALIDATION_ERROR (%s)", request.method, request.url.path, where)
        return JSONResponse(
            status_code=422,
            content={
                "detail": {
                    "code": "VALIDATION_ERROR",
                    "message": f"İstek geçersiz ({where}). Alanları ve değerleri kontrol edin.",
                }
            },
        )

    @application.get("/", response_class=HTMLResponse, include_in_schema=False)
    def index() -> str:
        """Durum sayfası (ilerleyen adımlarda ana arayüz olacak)."""
        return (TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")

    @application.get(
        "/health",
        response_class=PrettyJSONResponse,
        responses={
            200: {
                "description": "Uygulama ve veritabanı erişilebilir.",
                "content": {
                    "application/json": {
                        "example": {
                            "status": "ok",
                            "service": "ProteoView",
                            "version": APP_VERSION,
                            "database": "ok",
                        }
                    }
                },
            },
            503: {
                "description": "Veritabanına erişilemiyor.",
                "content": {
                    "application/json": {
                        "example": {
                            "status": "error",
                            "service": "ProteoView",
                            "version": APP_VERSION,
                            "database": "unreachable",
                        }
                    }
                },
            },
        },
        tags=["system"],
    )
    def health(request: Request) -> Response:
        """Sistemin ve veritabanının ayakta olduğunu bildirir (DB yoksa 503)."""
        body = {
            "status": "ok",
            "service": "ProteoView",
            "version": APP_VERSION,
            "database": "ok",
        }
        try:
            with request.app.state.db.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except Exception:
            logger.exception("Sağlık kontrolü: veritabanına ulaşılamadı")
            body["status"] = "error"
            body["database"] = "unreachable"
            return PrettyJSONResponse(content=body, status_code=503)
        return PrettyJSONResponse(content=body)

    application.include_router(samples.router)
    application.include_router(analysis.router)
    application.include_router(comparisons.router)
    application.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    application.include_router(structures.router)

    return application


app = create_app()
