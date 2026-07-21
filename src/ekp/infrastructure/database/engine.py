"""SQLAlchemy async engine and session factory."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from ekp.infrastructure.database.config import get_database_config

_engine = None
_sessionmaker = None


def get_engine():
    global _engine
    if _engine is None:
        config = get_database_config()
        _engine = create_async_engine(config.url, echo=False)
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        _sessionmaker = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _sessionmaker


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: commit one transaction per successful request."""
    maker = get_sessionmaker()
    async with maker() as session, session.begin():
        yield session


def reset_engine() -> None:
    """Reset the engine and sessionmaker (for testing)."""
    global _engine, _sessionmaker
    _engine = None
    _sessionmaker = None
