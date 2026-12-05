from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import answers, documents, search
from app.config import settings
from app.core.storage import build_qdrant_store

STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_PUBLIC_DIR = Path(__file__).resolve().parent / "static_public"


def create_app() -> FastAPI:
    read_only = settings.read_only
    app = FastAPI(
        title=settings.app_name,
        # 只读（公开）实例不暴露交互式文档与 openapi schema
        docs_url=None if read_only else "/docs",
        redoc_url=None if read_only else "/redoc",
        openapi_url=None if read_only else "/openapi.json",
    )
    app.include_router(documents.router)
    app.include_router(search.router)
    app.include_router(answers.router)
    app.state.store = build_qdrant_store()

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.mount(
        "/",
        StaticFiles(
            directory=STATIC_PUBLIC_DIR if read_only else STATIC_DIR, html=True
        ),
        name="static",
    )

    return app


app = create_app()
