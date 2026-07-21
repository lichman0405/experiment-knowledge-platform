"""ObjectStorage — S3-compatible storage abstraction.

Business modules MUST depend on this protocol, never on MinIO/OSS/S3 SDKs directly.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class StoredObject:
    """Metadata about a stored object."""

    key: str
    size_bytes: int
    sha256: str
    mime_type: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class ObjectStorage(ABC):
    """Protocol for all file storage operations.

    Stores PDFs, page images, sketches, stroke data, instrument data, and ENX.
    """

    @abstractmethod
    async def put(self, key: str, data: bytes, mime_type: str | None = None) -> StoredObject:
        """Store an object and return its metadata."""
        ...

    @abstractmethod
    async def get(self, key: str) -> bytes:
        """Retrieve an object by key."""
        ...

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete an object by key."""
        ...

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check whether an object exists."""
        ...

    @abstractmethod
    async def metadata(self, key: str) -> StoredObject | None:
        """Return metadata for an object, or None if it doesn't exist."""
        ...

    @abstractmethod
    async def verify_checksum(self, key: str, expected_sha256: str) -> bool:
        """Verify the stored object matches the expected SHA-256 hash."""
        ...

    @abstractmethod
    async def health(self) -> bool:
        """Check whether the object store is reachable."""
        ...
