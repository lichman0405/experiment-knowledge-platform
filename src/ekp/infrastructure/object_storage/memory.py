"""In-memory ObjectStorage adapter for unit tests."""

import hashlib

from ekp.infrastructure.object_storage.base import ObjectStorage, StoredObject


class InMemoryObjectStorage(ObjectStorage):
    """Deterministic in-memory storage. All data is lost when the instance is dropped."""

    def __init__(self) -> None:
        self._store: dict[str, bytes] = {}
        self._meta: dict[str, StoredObject] = {}

    @staticmethod
    def _sha256(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    async def put(self, key: str, data: bytes, mime_type: str | None = None) -> StoredObject:
        """Store an object. Raises if the key already exists (no silent overwrite)."""
        if key in self._store:
            raise FileExistsError(f"Object already exists: {key}")
        sha = self._sha256(data)
        obj = StoredObject(
            key=key,
            size_bytes=len(data),
            sha256=sha,
            mime_type=mime_type,
        )
        self._store[key] = data
        self._meta[key] = obj
        return obj

    async def get(self, key: str) -> bytes:
        if key not in self._store:
            raise FileNotFoundError(f"Object not found: {key}")
        return self._store[key]

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)
        self._meta.pop(key, None)

    async def exists(self, key: str) -> bool:
        return key in self._store

    async def metadata(self, key: str) -> StoredObject | None:
        return self._meta.get(key)

    async def verify_checksum(self, key: str, expected_sha256: str) -> bool:
        data = self._store.get(key)
        if data is None:
            return False
        return self._sha256(data) == expected_sha256

    async def health(self) -> bool:
        return True
