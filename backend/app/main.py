from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from app.api.routes.auth import router as auth_router
from app.api.routes.connectors import router as connectors_router
from app.api.routes.health import router as health_router
from app.api.routes.tasks import router as tasks_router
from app.api.routes.workspace import router as workspace_router
from app.core.config import Settings
from app.db.session import create_database_engine
from app.services.google_oidc import GoogleOIDC


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.settings = settings or Settings()
        application.state.google_provider = GoogleOIDC(application.state.settings)
        engine = create_database_engine(application.state.settings)
        application.state.engine = engine
        try:
            yield
        finally:
            engine.dispose()

    application = FastAPI(title="Athenas API", version="0.1.0", lifespan=lifespan)

    @application.middleware("http")
    async def private_responses(request: Request, call_next) -> Response:
        response = await call_next(request)
        if request.url.path.split("/", 2)[1] in {"auth", "tasks", "workspace", "integrations"}:
            response.headers["Cache-Control"] = "no-store"
        return response

    application.include_router(auth_router)
    application.include_router(health_router)
    application.include_router(tasks_router)
    application.include_router(workspace_router)
    application.include_router(connectors_router)
    return application


app = create_app()
