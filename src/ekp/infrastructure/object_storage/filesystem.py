"""Local filesystem ObjectStorage adapter for development."""

import hashlib
from pathlib import Path, PurePosixPath, PureWindowsPath

from ekp.infrastructure.object_storage.base import ObjectStorage, StoredObject


class LocalFilesystemObjectStorage(ObjectStorage):
    """Stores objects under a root directory. For local development only."""

    def __init__(self, root: str | Path = "./data/storage") -> None:
        self._root = Path(root)
        self._root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        """Resolve a storage key below the configured root."""
        if not key or "\\" in key:
            raise ValueError(f"Invalid object key: {key}")
        posix_key = PurePosixPath(key)
        windows_key = PureWindowsPath(key)
        if (
            posix_key.is_absolute()
            or windows_key.is_absolute()
            or windows_key.drive
            or any(part in {"", ".", ".."} for part in posix_key.parts)
        ):
            raise ValueError(f"Invalid object key: {key}")

        root = self._root.resolve()
        target = (root / Path(*posix_key.parts)).resolve()
        if not target.is_relative_to(root):
            raise ValueError(f"Invalid object key: {key}")
        return target

    @staticmethod
    def _sha256(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    async def put(self, key: str, data: bytes, mime_type: str | None = None) -> StoredObject:
        target = self._path(key)
        if target.exists():
            raise FileExistsError(f"Object already exists: {key}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        sha = self._sha256(data)
        obj = StoredObject(
            key=key,
            size_bytes=len(data),
            sha256=sha,
            mime_type=mime_type,
        )
        return obj

    async def get(self, key: str) -> bytes:
        target = self._path(key)
        if not target.is_file():
            raise FileNotFoundError(f"Object not found: {key}")
        return target.read_bytes()

    async def delete(self, key: str) -> None:
        target = self._path(key)
        if target.exists():
            target.unlink()

    async def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    async def metadata(self, key: str) -> StoredObject | None:
        target = self._path(key)
        if not target.is_file():
            return None
        data = target.read_bytes()
        sha = self._sha256(data)
        return StoredObject(
            key=key,
            size_bytes=len(data),
            sha256=sha,
        )

    async def verify_checksum(self, key: str, expected_sha256: str) -> bool:
        target = self._path(key)
        if not target.is_file():
            return False
        actual = self._sha256(target.read_bytes())
        return actual == expected_sha256

    async def health(self) -> bool:
        return self._root.exists()
