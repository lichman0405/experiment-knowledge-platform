"""Dependency injection — CurrentActor, database session, object storage."""

from dataclasses import dataclass, field
from typing import Protocol

from fastapi import HTTPException

from ekp.infrastructure.object_storage.base import ObjectStorage
from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage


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


# Defaults — tests override these via FastAPI dependency_overrides.
_default_storage: ObjectStorage = InMemoryObjectStorage()


def get_object_storage() -> ObjectStorage:
    return _default_storage


def get_current_actor() -> CurrentActor:
    """Deny by default until an authentication adapter injects an actor."""
    raise HTTPException(status_code=401, detail="Authentication required")
