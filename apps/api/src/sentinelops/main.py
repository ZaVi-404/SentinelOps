from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import RequestResponseEndpoint

from ops_simulator import OpsSimulator
from sentinelops.agent.graph import GraphRuntime
from sentinelops.api.routes import router
from sentinelops.application.analysis import AnalysisDispatcher, AnalysisRunner
from sentinelops.application.runbooks import RunbookService
from sentinelops.core.config import Settings, get_settings
from sentinelops.core.security import seed_demo_users
from sentinelops.infrastructure.db import models  # noqa: F401
from sentinelops.infrastructure.db.database import Database
from sentinelops.observability import configure as configure_observability
from sentinelops.observability import shutdown as shutdown_observability


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app_settings.ensure_runtime_directories()
        configure_observability(app_settings)
        database = Database(
            app_settings.database_url,
            pool_size=app_settings.database_pool_size,
            max_overflow=app_settings.database_max_overflow,
        )
        await database.create_schema()
        await seed_demo_users(database, app_settings)
        simulator = OpsSimulator()
        runbooks = RunbookService(database)
        await runbooks.seed_from_simulator(simulator)
        graph_runtime: GraphRuntime | None = None
        runner: AnalysisRunner | None = None
        if app_settings.execution_mode == "inline":
            graph_runtime = await GraphRuntime(app_settings, simulator, database).__aenter__()
            runner = AnalysisRunner(database, graph_runtime, app_settings)
        dispatcher = AnalysisDispatcher(runner, app_settings)
        app.state.settings = app_settings
        app.state.database = database
        app.state.graph_runtime = graph_runtime
        app.state.dispatcher = dispatcher
        app.state.runbooks = runbooks
        try:
            yield
        finally:
            await dispatcher.shutdown()
            if graph_runtime is not None:
                await graph_runtime.__aexit__(None, None, None)
            await database.dispose()
            shutdown_observability()

    application = FastAPI(
        title=app_settings.app_name,
        version="0.1.0",
        description="Evidence-driven incident response agent API",
        lifespan=lifespan,
        docs_url="/docs" if app_settings.environment != "production" else None,
        redoc_url=None,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Last-Event-ID"],
    )

    @application.middleware("http")
    async def add_security_headers(
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if app_settings.environment == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    application.include_router(router, prefix=app_settings.api_prefix)

    @application.get("/", include_in_schema=False)
    async def root() -> dict[str, Any]:
        return {
            "service": "sentinelops-api",
            "status": "ok",
            "docs": "/docs" if app_settings.environment != "production" else None,
        }

    return application


app = create_app()
