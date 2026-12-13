"""ProteoView FastAPI uygulamasının giriş noktası."""

import logging
import os

from fastapi import FastAPI

APP_VERSION = "0.1.0"

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("proteoview")


def create_app() -> FastAPI:
    """Uygulama fabrikası: FastAPI örneğini oluşturur ve uç noktaları kaydeder."""
    application = FastAPI(
        title="ProteoView",
        description="Protein 3B yapı görüntüleme ve analiz API'si",
        version=APP_VERSION,
    )

    @application.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        """Sistemin ayakta olduğunu bildirir."""
        return {"status": "ok", "version": APP_VERSION}

    return application


app = create_app()
