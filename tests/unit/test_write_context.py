"""Unit tests: write context (idempotency_key + trace_id) enforcement.

Proves that the three write services reject empty / whitespace-only context
parameters BEFORE any database or object-storage side effect occurs.
"""

import uuid
from unittest.mock import Mock

import pytest

from ekp.api.deps import CurrentActor
from ekp.modules.notebook.schemas import (
    CreateExperimentRequest,
    StrokeEventDTO,
    StrokeEventsRequest,
)
from ekp.modules.notebook.service import (
    append_stroke_events,
    create_experiment,
    upload_asset,
)

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _actor() -> CurrentActor:
    return CurrentActor(actor_id="test-user", roles={"user"})


def _body() -> CreateExperimentRequest:
    return CreateExperimentRequest(title="Test", experiment_type="material_synthesis")


def _stroke_body() -> StrokeEventsRequest:
    return StrokeEventsRequest(
        session_id=uuid.uuid4(),
        events=[
            StrokeEventDTO(
                event_id=uuid.uuid4(),
                sequence_no=1,
                event_type="stroke_begin",
                occurred_at="2026-07-21T00:00:00Z",
                payload={},
            )
        ],
    )


def _fresh_session() -> Mock:
    """Return a mock AsyncSession that records calls but performs no real work.

    If any DB-mutating method is called the mock will record the call but not
    fail — the test assertions check that they were *not* called.
    """
    s = Mock()
    # _get_authorized_experiment needs a realistic return for the
    # upload_asset / append_stroke_events tests that pass non-empty keys and
    # proceed past the guard into authorization logic.
    exp_mock = Mock()
    exp_mock.current_version = 1
    # Emulate scalar_one_or_none → return an Experiment-like object
    exec_mock = Mock()
    exec_mock.scalar_one_or_none.return_value = exp_mock
    s.execute.return_value = exec_mock
    s.get.return_value = exp_mock
    return s


# ============================================================================
# create_experiment — empty context rejected
# ============================================================================


@pytest.mark.asyncio
async def test_create_experiment_rejects_empty_idempotency_key() -> None:
    """create_experiment rejects idempotency_key="" before any DB access."""
    session = _fresh_session()
    with pytest.raises(ValueError, match="idempotency_key"):
        await create_experiment(session, _actor(), _body(), "", "trace-abc123")
    session.add.assert_not_called()
    session.flush.assert_not_called()


@pytest.mark.asyncio
async def test_create_experiment_rejects_whitespace_idempotency_key() -> None:
    """create_experiment rejects idempotency_key="   " before any DB access."""
    session = _fresh_session()
    with pytest.raises(ValueError, match="idempotency_key"):
        await create_experiment(session, _actor(), _body(), "   ", "trace-abc123")
    session.add.assert_not_called()
    session.flush.assert_not_called()


@pytest.mark.asyncio
async def test_create_experiment_rejects_empty_trace_id() -> None:
    """create_experiment rejects trace_id="" before any DB access."""
    session = _fresh_session()
    with pytest.raises(ValueError, match="trace_id"):
        await create_experiment(session, _actor(), _body(), "idem-ok", "")
    session.add.assert_not_called()
    session.flush.assert_not_called()


@pytest.mark.asyncio
async def test_create_experiment_rejects_whitespace_trace_id() -> None:
    """create_experiment rejects trace_id="  " before any DB access."""
    session = _fresh_session()
    with pytest.raises(ValueError, match="trace_id"):
        await create_experiment(session, _actor(), _body(), "idem-ok", "  ")
    session.add.assert_not_called()
    session.flush.assert_not_called()


# ============================================================================
# append_stroke_events — empty context rejected
# ============================================================================


@pytest.mark.asyncio
async def test_append_stroke_events_rejects_empty_idempotency_key() -> None:
    """append_stroke_events rejects idempotency_key="" before any DB access."""
    session = _fresh_session()
    exp_id = uuid.uuid4()
    with pytest.raises(ValueError, match="idempotency_key"):
        await append_stroke_events(session, _actor(), exp_id, _stroke_body(), "", "trace-abc123")
    session.add.assert_not_called()
    session.flush.assert_not_called()


@pytest.mark.asyncio
async def test_append_stroke_events_rejects_empty_trace_id() -> None:
    """append_stroke_events rejects trace_id="" before any DB access."""
    session = _fresh_session()
    exp_id = uuid.uuid4()
    with pytest.raises(ValueError, match="trace_id"):
        await append_stroke_events(session, _actor(), exp_id, _stroke_body(), "idem-ok", "")
    session.add.assert_not_called()
    session.flush.assert_not_called()


# ============================================================================
# upload_asset — empty context rejected
# ============================================================================


@pytest.mark.asyncio
async def test_upload_asset_rejects_empty_idempotency_key() -> None:
    """upload_asset rejects idempotency_key="" before any DB/storage access."""
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    session = _fresh_session()
    storage = InMemoryObjectStorage()
    with pytest.raises(ValueError, match="idempotency_key"):
        await upload_asset(
            session,
            storage,
            _actor(),
            uuid.uuid4(),
            b"data",
            "test.dat",
            "other",
            idempotency_key="",
            trace_id="trace-abc123",
        )
    session.add.assert_not_called()
    session.flush.assert_not_called()
    assert len(storage._store) == 0, "No objects should be written to storage"


@pytest.mark.asyncio
async def test_upload_asset_rejects_empty_trace_id() -> None:
    """upload_asset rejects trace_id="" before any DB/storage access."""
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    session = _fresh_session()
    storage = InMemoryObjectStorage()
    with pytest.raises(ValueError, match="trace_id"):
        await upload_asset(
            session,
            storage,
            _actor(),
            uuid.uuid4(),
            b"data",
            "test.dat",
            "other",
            idempotency_key="idem-ok",
            trace_id="",
        )
    session.add.assert_not_called()
    session.flush.assert_not_called()
    assert len(storage._store) == 0, "No objects should be written to storage"
