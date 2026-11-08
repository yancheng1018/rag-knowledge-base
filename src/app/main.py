from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import answers, documents, search
from app.config import settings
from app.core.storage import build_qdrant_store

STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)
    app.include_router(documents.router)
    app.include_router(search.router)
    app.include_router(answers.router)
    app.state.store = build_qdrant_store()

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")

    return app


app = create_app()
