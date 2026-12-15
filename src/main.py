"""ProteoView FastAPI uygulamasının giriş noktası."""

import json
import logging
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from src.errors import ProteoViewError

APP_VERSION = "0.1.0"
TEMPLATES_DIR = Path(__file__).parent / "templates"

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("proteoview")


class PrettyJSONResponse(Response):
    """Girintili ve Türkçe karakterleri koruyan, okunaklı JSON yanıtı."""

    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=False, indent=2).encode("utf-8")


def create_app() -> FastAPI:
    """Uygulama fabrikası: FastAPI örneğini oluşturur ve uç noktaları kaydeder."""
    application = FastAPI(
        title="ProteoView",
        description="Protein 3B yapı görüntüleme ve analiz API'si",
        version=APP_VERSION,
    )

    @application.exception_handler(ProteoViewError)
    async def handle_domain_error(request: Request, exc: ProteoViewError) -> JSONResponse:
        """Alan hatalarını standart {"detail": {"code", "message"}} biçimine çevirir."""
        logger.warning("%s %s -> %s", request.method, request.url.path, exc.code)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": {"code": exc.code, "message": exc.message}},
        )

    @application.get("/", response_class=HTMLResponse, include_in_schema=False)
    def index() -> str:
        """Durum sayfası (ilerleyen adımlarda ana arayüz olacak)."""
        return (TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")

    @application.get("/health", response_class=PrettyJSONResponse, tags=["system"])
    def health() -> dict[str, str]:
        """Sistemin ayakta olduğunu bildirir."""
        return {
            "status": "ok",
            "service": "ProteoView",
            "version": APP_VERSION,
        }

    return application


app = create_app()
