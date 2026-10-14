from fastapi import FastAPI

from app.api import answers, documents, search
from app.config import settings


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)
    app.include_router(documents.router)
    app.include_router(search.router)
    app.include_router(answers.router)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
