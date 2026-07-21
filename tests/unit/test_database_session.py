"""Unit tests for the API transaction boundary."""

from contextlib import AbstractAsyncContextManager

import pytest

from ekp.infrastructure.database import engine as engine_module


class _Transaction(AbstractAsyncContextManager):
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        self.committed = exc_type is None
        self.rolled_back = exc_type is not None


class _Session(AbstractAsyncContextManager):
    def __init__(self) -> None:
        self.transaction = _Transaction()

    def begin(self) -> _Transaction:
        return self.transaction

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        return None


class _SessionMaker:
    def __init__(self, session: _Session) -> None:
        self.session = session

    def __call__(self) -> _Session:
        return self.session


@pytest.mark.asyncio
async def test_session_dependency_commits_successful_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = _Session()
    monkeypatch.setattr(engine_module, "get_sessionmaker", lambda: _SessionMaker(session))

    dependency = engine_module.get_session()
    yielded = await anext(dependency)
    with pytest.raises(StopAsyncIteration):
        await anext(dependency)

    assert yielded is session
    assert session.transaction.committed is True
    assert session.transaction.rolled_back is False


@pytest.mark.asyncio
async def test_session_dependency_rolls_back_failed_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = _Session()
    monkeypatch.setattr(engine_module, "get_sessionmaker", lambda: _SessionMaker(session))

    dependency = engine_module.get_session()
    await anext(dependency)
    with pytest.raises(RuntimeError, match="request failed"):
        await dependency.athrow(RuntimeError("request failed"))

    assert session.transaction.committed is False
    assert session.transaction.rolled_back is True
