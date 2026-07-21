"""Unit tests for object-storage compensation and orphan signaling."""

import uuid
from unittest.mock import AsyncMock, Mock

import pytest

from ekp.api.deps import CurrentActor
from ekp.infrastructure.database.models import Experiment
from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage
from ekp.modules.notebook.service import OrphanedObjectError, upload_asset


class _DeleteFailingStorage(InMemoryObjectStorage):
    async def delete(self, key: str) -> None:
        raise RuntimeError(f"cannot delete {key}")


def _failing_session(experiment: Experiment) -> Mock:
    authorized_result = Mock()
    authorized_result.scalar_one_or_none.return_value = experiment
    unique_result = Mock()
    unique_result.scalar_one_or_none.return_value = None

    session = Mock()
    session.execute = AsyncMock(side_effect=[authorized_result, unique_result])
    # session.get() returns the experiment for provenance version lookup
    session.get = AsyncMock(return_value=experiment)
    session.flush = AsyncMock(side_effect=RuntimeError("database write failed"))
    return session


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
    session = _failing_session(experiment)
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
    session = _failing_session(experiment)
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
        )

    assert len(storage._store) == 1
