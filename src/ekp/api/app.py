"""FastAPI application factory."""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from ekp import __version__
from ekp.api.errors import (
    generate_trace_id,
    generic_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)


def create_app() -> FastAPI:
    """Build the FastAPI application."""

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        """Startup and shutdown logic."""
        # Startup: connections will be initialized here in later phases.
        yield
        # Shutdown: connections will be closed here in later phases.

    app = FastAPI(
        title="Experiment Knowledge Platform",
        version=__version__,
        lifespan=lifespan,
    )

    # ------------------------------------------------------------------
    # Trace ID middleware — runs first so every request gets a trace_id
    # ------------------------------------------------------------------

    @app.middleware("http")
    async def trace_id_middleware(request: Request, call_next):
        trace_id = generate_trace_id()
        request.state.trace_id = trace_id
        response = await call_next(request)
        response.headers["X-Trace-Id"] = trace_id
        return response

    # ------------------------------------------------------------------
    # Unified error handlers — convert all HTTP errors to {code, message, details, trace_id}
    # ------------------------------------------------------------------

    app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # pyright: ignore[reportArgumentType]
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # pyright: ignore[reportArgumentType]
    app.add_exception_handler(Exception, generic_exception_handler)  # pyright: ignore[reportArgumentType]

    # CORS — tighten origins in production.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Health and readiness probes.
    @app.get("/health", tags=["probes"])
    async def health() -> dict[str, str]:
        """Liveness probe. Returns 200 when the process is running."""
        return {"status": "ok"}

    @app.get("/ready", tags=["probes"])
    async def ready() -> dict[str, Any]:
        """Readiness probe. Returns 200 when dependencies are reachable."""
        # In future phases this will check DB, object store, and model adapters.
        return {"status": "ready", "version": __version__}

    # Register module routers.
    from ekp.modules.notebook.router import router as notebook_router

    app.include_router(notebook_router)

    return app
