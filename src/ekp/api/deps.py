"""Dependency injection — CurrentActor, database session, object storage, trace_id."""

import os
from dataclasses import dataclass, field
from typing import Protocol

from fastapi import HTTPException, Request

from ekp.infrastructure.object_storage.base import ObjectStorage
from ekp.infrastructure.object_storage.filesystem import LocalFilesystemObjectStorage


@dataclass
class CurrentActor:
    """Injected by the authentication layer. For tests, override via DI."""

    actor_id: str
    roles: set[str] = field(default_factory=set)
    project_ids: set[str] = field(default_factory=set)

    @property
    def is_privileged(self) -> bool:
        """Service identities and platform admins can access every project."""
        return bool(self.roles & {"service", "admin"})

    def can_access_project(self, project_id: str | None) -> bool:
        """Return whether this actor may create or access data in a project.

        A missing project identifies a personal experiment. Existing personal
        experiments still require owner access in the Notebook service.
        """
        return project_id is None or self.is_privileged or project_id in self.project_ids


class ObjectStorageProvider(Protocol):
    """Protocol for providing an ObjectStorage instance."""

    def __call__(self) -> ObjectStorage: ...


# Lazy/cached singleton — avoids creating a new instance on every dependency call.
# Tests override this via FastAPI dependency_overrides.
_storage: ObjectStorage | None = None


def get_object_storage() -> ObjectStorage:
    """Return the configured ObjectStorage instance.

    Runtime default: LocalFilesystemObjectStorage rooted at OBJECT_STORAGE_ROOT
    (default ``./data/storage``). InMemoryObjectStorage is never used as a
    production default; it is available only through explicit test overrides.
    """
    global _storage
    if _storage is None:
        root = os.getenv("OBJECT_STORAGE_ROOT", "./data/storage")
        _storage = LocalFilesystemObjectStorage(root=root)
    return _storage


def reset_object_storage() -> None:
    """Reset the cached storage instance (for testing)."""
    global _storage
    _storage = None


def get_current_actor() -> CurrentActor:
    """Deny by default until an authentication adapter injects an actor."""
    raise HTTPException(status_code=401, detail="Authentication required")


def get_trace_id(request: Request) -> str:
    """FastAPI dependency: return the request trace_id set by TraceIdMiddleware."""
    return getattr(request.state, "trace_id", "unknown")
