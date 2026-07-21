"""Unit tests: ObjectStorage adapter contract."""

import hashlib
import tempfile

import pytest

from ekp.infrastructure.object_storage.base import ObjectStorage
from ekp.infrastructure.object_storage.filesystem import LocalFilesystemObjectStorage
from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage


@pytest.fixture(params=["memory", "filesystem"])
async def storage(request) -> ObjectStorage:
    """Parameterized fixture: runs each test against both adapters."""
    if request.param == "memory":
        s = InMemoryObjectStorage()
    else:
        tmp = tempfile.mkdtemp(prefix="ekp_test_")
        s = LocalFilesystemObjectStorage(root=tmp)
    yield s
    # Cleanup for filesystem
    if request.param == "filesystem":
        import shutil

        shutil.rmtree(s._root, ignore_errors=True)


@pytest.mark.asyncio
async def test_put_and_get(storage: ObjectStorage):
    data = b"hello world"
    obj = await storage.put("test/hello.txt", data, mime_type="text/plain")
    assert obj.key == "test/hello.txt"
    assert obj.size_bytes == len(data)
    assert obj.sha256 == hashlib.sha256(data).hexdigest()
    assert obj.mime_type == "text/plain"

    retrieved = await storage.get("test/hello.txt")
    assert retrieved == data


@pytest.mark.asyncio
async def test_exists(storage: ObjectStorage):
    assert not await storage.exists("nonexistent")
    await storage.put("test/exists.txt", b"data")
    assert await storage.exists("test/exists.txt")


@pytest.mark.asyncio
async def test_put_existing_fails(storage: ObjectStorage):
    await storage.put("test/overwrite.txt", b"first")
    with pytest.raises(FileExistsError):
        await storage.put("test/overwrite.txt", b"second")


@pytest.mark.asyncio
async def test_delete(storage: ObjectStorage):
    await storage.put("test/delete.txt", b"data")
    assert await storage.exists("test/delete.txt")
    await storage.delete("test/delete.txt")
    assert not await storage.exists("test/delete.txt")


@pytest.mark.asyncio
async def test_get_missing_raises(storage: ObjectStorage):
    with pytest.raises(FileNotFoundError):
        await storage.get("nonexistent")


@pytest.mark.asyncio
async def test_metadata(storage: ObjectStorage):
    data = b"metadata test"
    await storage.put("test/meta.txt", data, mime_type="text/plain")

    meta = await storage.metadata("test/meta.txt")
    assert meta is not None
    assert meta.key == "test/meta.txt"
    assert meta.size_bytes == len(data)
    assert meta.sha256 == hashlib.sha256(data).hexdigest()

    assert await storage.metadata("nonexistent") is None


@pytest.mark.asyncio
async def test_verify_checksum(storage: ObjectStorage):
    data = b"checksum test"
    sha = hashlib.sha256(data).hexdigest()
    await storage.put("test/checksum.txt", data)

    assert await storage.verify_checksum("test/checksum.txt", sha) is True
    assert await storage.verify_checksum("test/checksum.txt", "a" * 64) is False
    assert await storage.verify_checksum("nonexistent", sha) is False


@pytest.mark.asyncio
async def test_health(storage: ObjectStorage):
    assert await storage.health() is True


@pytest.mark.asyncio
async def test_sha256_integrity(storage: ObjectStorage):
    """SHA-256 hash is computed correctly and verified."""
    data = b"integrity check data"
    obj = await storage.put("test/integrity.bin", data)
    expected = hashlib.sha256(data).hexdigest()
    assert obj.sha256 == expected
    assert obj.size_bytes == len(data)


@pytest.mark.asyncio
async def test_multiple_keys(storage: ObjectStorage):
    """Multiple objects with different keys."""
    await storage.put("a.txt", b"a")
    await storage.put("b.txt", b"bb")
    await storage.put("sub/c.txt", b"ccc")

    assert await storage.exists("a.txt")
    assert await storage.exists("b.txt")
    assert await storage.exists("sub/c.txt")
    assert await storage.get("a.txt") == b"a"
    assert await storage.get("b.txt") == b"bb"
    assert await storage.get("sub/c.txt") == b"ccc"


def test_memory_storage_isolation():
    """Each InMemoryObjectStorage instance is independent."""
    s1 = InMemoryObjectStorage()
    s2 = InMemoryObjectStorage()
    import asyncio

    async def run():
        await s1.put("test.txt", b"data1")
        await s2.put("test.txt", b"data2")
        assert await s1.get("test.txt") == b"data1"
        assert await s2.get("test.txt") == b"data2"

    asyncio.run(run())


def test_filesystem_path_traversal_rejected():
    """LocalFilesystemObjectStorage rejects path traversal attempts."""
    import asyncio

    async def run():
        fs = LocalFilesystemObjectStorage(root=tempfile.mkdtemp())
        with pytest.raises(ValueError):
            await fs.put("../escape.txt", b"data")
        with pytest.raises(ValueError):
            await fs.put("a/../../etc/passwd", b"data")

    asyncio.run(run())


@pytest.mark.parametrize(
    "key",
    [
        "/absolute.txt",
        "\\absolute.txt",
        "C:/absolute.txt",
        "C:\\absolute.txt",
        "a/../escape.txt",
        "a\\..\\escape.txt",
        "",
    ],
)
def test_filesystem_rejects_non_relative_object_keys(key: str) -> None:
    import asyncio

    async def run() -> None:
        fs = LocalFilesystemObjectStorage(root=tempfile.mkdtemp())
        with pytest.raises(ValueError):
            await fs.put(key, b"data")

    asyncio.run(run())
