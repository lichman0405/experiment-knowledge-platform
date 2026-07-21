"""Unit tests for object-storage compensation and orphan signaling."""

import uuid
from unittest.mock import Mock

import pytest

from ekp.api.deps import CurrentActor
from ekp.infrastructure.database.models import Experiment
from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage
from ekp.modules.notebook.service import OrphanedObjectError, upload_asset


class _DeleteFailingStorage(InMemoryObjectStorage):
    async def delete(self, key: str) -> None:
        raise RuntimeError(f"cannot delete {key}")


class _ExecuteResult:
    """Simulates a result from INSERT ... ON CONFLICT DO NOTHING RETURNING.

    .first() returns a truthy value → row was inserted → slot reserved.
    """

    def first(self) -> str:
        return "reserved"


class _FailingSession:
    """A session-like object that raises on flush to simulate DB write failure."""

    def __init__(self, experiment: Experiment):
        self._experiment = experiment
        self._call_index = 0

    async def execute(self, *args, **kwargs):
        idx = self._call_index
        self._call_index += 1
        if idx == 0:
            # _get_authorized_experiment SELECT (now runs before idempotency)
            m = Mock()
            m.scalar_one_or_none.return_value = self._experiment
            return m
        elif idx == 1:
            # _reserve_idempotency INSERT → rowcount > 0
            return _ExecuteResult()
        else:
            # object_key uniqueness SELECT
            m = Mock()
            m.scalar_one_or_none.return_value = None
            return m

    async def get(self, *args, **kwargs):
        return self._experiment

    async def flush(self):
        raise RuntimeError("database write failed")

    def add(self, *args):
        pass


@pytest.mark.asyncio
async def test_database_failure_deletes_uploaded_object() -> None:
    experiment_id = uuid.uuid4()
    actor = CurrentActor(actor_id="owner", roles={"user"})
    experiment = Experiment(
        id=experiment_id,
        experiment_type="material_synthesis",
        title="Compensation",
        created_by=actor.actor_id,
    )
    session = _FailingSession(experiment)
    storage = InMemoryObjectStorage()

    with pytest.raises(RuntimeError, match="database write failed"):
        await upload_asset(
            session,
            storage,
            actor,
            experiment_id,
            b"content",
            "asset.bin",
            "other",
            idempotency_key="compensation-test-1",
            trace_id="trace-comp-1",
        )

    assert storage._store == {}


@pytest.mark.asyncio
async def test_cleanup_failure_raises_governable_orphan_error() -> None:
    experiment_id = uuid.uuid4()
    actor = CurrentActor(actor_id="owner", roles={"user"})
    experiment = Experiment(
        id=experiment_id,
        experiment_type="material_synthesis",
        title="Orphan",
        created_by=actor.actor_id,
    )
    session = _FailingSession(experiment)
    storage = _DeleteFailingStorage()

    with pytest.raises(OrphanedObjectError, match="requires reconciliation"):
        await upload_asset(
            session,
            storage,
            actor,
            experiment_id,
            b"content",
            "asset.bin",
            "other",
            idempotency_key="orphan-test-1",
            trace_id="trace-orphan-1",
        )

    assert len(storage._store) == 1
