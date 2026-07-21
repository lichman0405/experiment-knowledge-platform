"""FastAPI application factory."""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ekp import __version__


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
