"""Integration test fixtures.

Requires a running PostgreSQL instance. Configure via environment variables:
  TEST_DB_URL=postgresql+asyncpg://user:pass@host:port/dbname
The database must already be migrated with ``alembic upgrade head``. Tests do
not use ``metadata.create_all`` because that would bypass migration coverage.
"""

import os

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

# Database URLs from environment or defaults
TEST_DB_URL = os.getenv(
    "TEST_DB_URL", "postgresql+asyncpg://ekp:ekp_dev_password@localhost:5432/ekp_test"
)


@pytest.fixture(scope="session")
def storage():
    """In-memory object storage for tests."""
    return InMemoryObjectStorage()


@pytest_asyncio.fixture(scope="session")
async def engine():
    """Connect only to a real PostgreSQL schema already migrated by Alembic."""
    engine = create_async_engine(TEST_DB_URL, echo=False, poolclass=NullPool)

    try:
        async with engine.connect() as conn:
            revision = await conn.scalar(text("SELECT version_num FROM alembic_version"))
    except Exception as error:
        await engine.dispose()
        pytest.fail(f"PostgreSQL integration database is unavailable: {error}")

    if revision != "001":
        await engine.dispose()
        pytest.fail(f"Expected Alembic revision 001, found {revision!r}")

    yield engine

    await engine.dispose()


@pytest.fixture
def session_factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def session(session_factory):
    """Provide a transactional database session.

    Each test runs in its own transaction that is rolled back after the test,
    keeping the database clean between tests.
    """
    async with session_factory() as session:
        await session.begin()
        try:
            yield session
        finally:
            await session.rollback()
