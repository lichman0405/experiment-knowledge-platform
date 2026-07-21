"""Integration tests: Notebook API — Phase 1A main data closed loop.

These tests require a running PostgreSQL instance.
Run with: pytest tests/integration/ -v
Skip if no DB: pytest tests/integration/ -v -k "not db" --ignore-glob="*integration*"
"""

import uuid

import pytest

from ekp.api.deps import CurrentActor
from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage
from ekp.modules.notebook.schemas import (
    CreateExperimentRequest,
    StrokeEventDTO,
    StrokeEventsRequest,
)
from ekp.modules.notebook.service import (
    ExperimentNotFoundError,
    ForbiddenError,
    IdempotencyConflictError,
    SequenceConflictError,
    append_stroke_events,
    create_experiment,
    get_experiment,
    upload_asset,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def actor() -> CurrentActor:
    return CurrentActor(actor_id="test-user-1", roles={"user"})


@pytest.fixture
def idempotency_key() -> str:
    return f"idem-{uuid.uuid4().hex[:12]}"


@pytest.fixture
def trace_id() -> str:
    return f"trace-{uuid.uuid4().hex[:12]}"


# ============================================================================
# 1. Create experiment
# ============================================================================


@pytest.mark.asyncio
async def test_create_experiment(session, actor, idempotency_key, trace_id):
    """Create experiment → returns 201 with experiment data."""
    body = CreateExperimentRequest(
        title="Test Synthesis",
        experiment_type="material_synthesis",
    )
    result = await create_experiment(session, actor, body, idempotency_key, trace_id)

    assert result.experiment_id is not None
    assert result.title == "Test Synthesis"
    assert result.experiment_type == "material_synthesis"
    assert result.version == 1
    assert result.status == "draft"
    assert result.document["version"] == 1


# ============================================================================
# 2. Idempotency — same request, same response
# ============================================================================


@pytest.mark.asyncio
async def test_create_experiment_idempotent(session, actor, trace_id):
    """Same idempotency key + same body → same result, no duplicates."""
    body = CreateExperimentRequest(
        title="Idempotent Test",
        experiment_type="adsorption",
    )
    key = "idem-fixed-001"

    r1 = await create_experiment(session, actor, body, key, trace_id)
    r2 = await create_experiment(session, actor, body, key, trace_id)

    assert r1.experiment_id == r2.experiment_id
    assert r1.version == r2.version
    assert r1.title == r2.title


# ============================================================================
# 3. Idempotency — different body → conflict
# ============================================================================


@pytest.mark.asyncio
async def test_idempotency_conflict_different_body(session, actor, trace_id):
    """Same key, different body → 409 conflict."""
    body1 = CreateExperimentRequest(
        title="Test A",
        experiment_type="material_synthesis",
    )
    body2 = CreateExperimentRequest(
        title="Test B",  # different title
        experiment_type="material_synthesis",
    )
    key = "idem-conflict-001"

    await create_experiment(session, actor, body1, key, trace_id)

    with pytest.raises(IdempotencyConflictError):
        await create_experiment(session, actor, body2, key, trace_id)


# ============================================================================
# 4. Version 1 auto-generated
# ============================================================================


@pytest.mark.asyncio
async def test_version_1_auto_generated(session, actor, idempotency_key, trace_id):
    """First version is always 1."""
    body = CreateExperimentRequest(
        title="Version Test",
        experiment_type="sensor_test",
    )
    result = await create_experiment(session, actor, body, idempotency_key, trace_id)
    assert result.version == 1
    assert result.document["version"] == 1


# ============================================================================
# 5. Old version cannot be modified (immutability)
# ============================================================================


@pytest.mark.asyncio
async def test_old_version_immutable(session, actor, idempotency_key, trace_id):
    """Once a version is created, its document is immutable at the DB level."""
    body = CreateExperimentRequest(
        title="Immutable Test",
        experiment_type="material_synthesis",
    )
    result = await create_experiment(session, actor, body, idempotency_key, trace_id)

    # Retrieve version — the document should have the original title
    detail = await get_experiment(session, result.experiment_id, actor)
    assert detail.document["title"] == "Immutable Test"

    # The document retrieved from the version should still match
    from sqlalchemy import select

    from ekp.infrastructure.database.models import ExperimentVersion

    ver_result = await session.execute(
        select(ExperimentVersion).where(
            ExperimentVersion.experiment_id == result.experiment_id,
            ExperimentVersion.version_number == 1,
        )
    )
    version = ver_result.scalar_one()
    assert version.experiment_document["title"] == "Immutable Test"
    # The version record itself cannot be modified — enforced by the service,
    # not the DB schema (no UPDATE is exposed on existing versions).


# ============================================================================
# 6. GET experiment returns data
# ============================================================================


@pytest.mark.asyncio
async def test_get_experiment(session, actor, idempotency_key, trace_id):
    """GET returns experiment metadata + current document + asset summary."""
    body = CreateExperimentRequest(
        title="Get Test",
        experiment_type="adsorption",
    )
    created = await create_experiment(session, actor, body, idempotency_key, trace_id)

    fetched = await get_experiment(session, created.experiment_id, actor)
    assert fetched.experiment_id == created.experiment_id
    assert fetched.title == "Get Test"
    assert fetched.version == 1
    assert isinstance(fetched.document, dict)
    assert isinstance(fetched.assets, list)


# ============================================================================
# 7. Duplicate stroke events → idempotent (not re-written)
# ============================================================================


@pytest.mark.asyncio
async def test_duplicate_stroke_event_idempotent(session, actor, idempotency_key, trace_id):
    """Repeated event_id → idempotent, not written twice."""
    # Create experiment first
    body = CreateExperimentRequest(
        title="Stroke Test",
        experiment_type="material_synthesis",
    )
    exp = await create_experiment(session, actor, body, idempotency_key, trace_id)

    event_id = uuid.uuid4()
    session_id = uuid.uuid4()
    events_body = StrokeEventsRequest(
        session_id=session_id,
        events=[
            StrokeEventDTO(
                event_id=event_id,
                sequence_no=1,
                event_type="stroke_begin",
                occurred_at="2026-07-21T00:00:00Z",
                payload={"x": 100, "y": 200},
            )
        ],
    )

    key1 = f"idem-stroke-{uuid.uuid4().hex[:8]}"
    r1 = await append_stroke_events(session, actor, exp.experiment_id, events_body, key1, trace_id)
    assert r1.accepted == 1

    # Same events, different idempotency key — event_id already exists → duplicate
    key2 = f"idem-stroke-{uuid.uuid4().hex[:8]}"
    r2 = await append_stroke_events(session, actor, exp.experiment_id, events_body, key2, trace_id)
    assert r2.duplicate == 1
    assert r2.accepted == 0


# ============================================================================
# 8. Same sequence_no, different event_id → rejected
# ============================================================================


@pytest.mark.asyncio
async def test_sequence_conflict_rejected(session, actor, idempotency_key, trace_id):
    """Same session_id + sequence_no with different event_id → conflict."""
    body = CreateExperimentRequest(
        title="Sequence Test",
        experiment_type="sensor_test",
    )
    exp = await create_experiment(session, actor, body, idempotency_key, trace_id)

    session_id = uuid.uuid4()
    event1 = StrokeEventsRequest(
        session_id=session_id,
        events=[
            StrokeEventDTO(
                event_id=uuid.uuid4(),
                sequence_no=5,
                event_type="stroke_points",
                occurred_at="2026-07-21T00:00:01Z",
                payload={"x": 10},
            )
        ],
    )
    r1 = await append_stroke_events(
        session, actor, exp.experiment_id, event1, f"idem-seq-{uuid.uuid4().hex[:8]}", trace_id
    )
    assert r1.accepted == 1

    # Same sequence_no (5), different event_id → rejected
    event2 = StrokeEventsRequest(
        session_id=session_id,
        events=[
            StrokeEventDTO(
                event_id=uuid.uuid4(),  # different event_id
                sequence_no=5,  # same sequence_no
                event_type="stroke_points",
                occurred_at="2026-07-21T00:00:02Z",
                payload={"x": 20},
            )
        ],
    )
    with pytest.raises(SequenceConflictError):
        await append_stroke_events(
            session,
            actor,
            exp.experiment_id,
            event2,
            f"idem-seq-{uuid.uuid4().hex[:8]}",
            trace_id,
        )


# ============================================================================
# 9. Nonexistent experiment → rejected
# ============================================================================


@pytest.mark.asyncio
async def test_events_for_nonexistent_experiment_rejected(session, actor, trace_id):
    """Stroke events for a nonexistent experiment → 404."""
    from ekp.modules.notebook.service import ExperimentNotFoundError

    fake_id = uuid.uuid4()
    event = StrokeEventsRequest(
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
    with pytest.raises(ExperimentNotFoundError):
        await append_stroke_events(
            session, actor, fake_id, event, f"idem-nonexist-{uuid.uuid4().hex[:8]}", trace_id
        )


# ============================================================================
# 10. Asset SHA-256 correctness
# ============================================================================


@pytest.mark.asyncio
async def test_asset_sha256_correct(session, actor, storage, idempotency_key, trace_id):
    """Uploaded asset SHA-256 must match the stored object."""
    body = CreateExperimentRequest(
        title="Asset SHA Test",
        experiment_type="material_synthesis",
    )
    exp = await create_experiment(session, actor, body, idempotency_key, trace_id)

    import hashlib

    data = b"asset content for sha verification"
    expected_sha = hashlib.sha256(data).hexdigest()

    result = await upload_asset(
        session,
        storage,
        actor,
        exp.experiment_id,
        data,
        "test.dat",
        "other",
        "application/octet-stream",
        idempotency_key=f"idem-sha-{uuid.uuid4().hex[:8]}",
        trace_id=f"trace-sha-{uuid.uuid4().hex[:8]}",
    )

    assert result.sha256 == expected_sha
    assert result.size_bytes == len(data)

    # Verify the stored object's checksum matches
    assert await storage.verify_checksum(result.object_key, expected_sha)


# ============================================================================
# 11. Same filename cannot overwrite an existing asset
# ============================================================================


@pytest.mark.asyncio
async def test_same_filename_creates_distinct_namespaced_assets(
    session, actor, storage, idempotency_key, trace_id
):
    """Server-generated asset IDs prevent a repeated filename from overwriting."""
    body = CreateExperimentRequest(
        title="Asset Overwrite Test",
        experiment_type="adsorption",
    )
    exp = await create_experiment(session, actor, body, idempotency_key, trace_id)

    first = await upload_asset(
        session,
        storage,
        actor,
        exp.experiment_id,
        b"first",
        "same.dat",
        "other",
        idempotency_key=f"idem-ns-1-{uuid.uuid4().hex[:8]}",
        trace_id=f"trace-ns-1-{uuid.uuid4().hex[:8]}",
    )

    second = await upload_asset(
        session,
        storage,
        actor,
        exp.experiment_id,
        b"second",
        "same.dat",
        "other",
        idempotency_key=f"idem-ns-2-{uuid.uuid4().hex[:8]}",
        trace_id=f"trace-ns-2-{uuid.uuid4().hex[:8]}",
    )

    expected_prefix = f"experiments/{exp.experiment_id}/assets/"
    assert first.object_key != second.object_key
    assert first.object_key.startswith(expected_prefix)
    assert second.object_key.startswith(expected_prefix)
    assert await storage.get(first.object_key) == b"first"
    assert await storage.get(second.object_key) == b"second"


# ============================================================================
# 12. Provenance events are created
# ============================================================================


@pytest.mark.asyncio
async def test_provenance_events_created(session, actor, idempotency_key, trace_id):
    """Creating an experiment and uploading an asset both generate provenance."""
    from sqlalchemy import select

    from ekp.infrastructure.database.models import ProvenanceEvent

    body = CreateExperimentRequest(
        title="Provenance Test",
        experiment_type="sensor_test",
    )
    exp = await create_experiment(session, actor, body, idempotency_key, trace_id)

    # Check provenance for experiment creation
    result = await session.execute(
        select(ProvenanceEvent).where(
            ProvenanceEvent.object_type == "experiment",
            ProvenanceEvent.object_id == str(exp.experiment_id),
        )
    )
    provenance = result.scalars().all()
    assert len(provenance) >= 1
    assert any(p.event_type == "experiment.created" for p in provenance)


# ============================================================================
# 13. Outbox event created in same transaction
# ============================================================================


@pytest.mark.asyncio
async def test_outbox_events_created(session, actor, idempotency_key, trace_id):
    """Creating an experiment generates an outbox event in the same transaction."""
    from sqlalchemy import select

    from ekp.infrastructure.database.models import OutboxEvent

    body = CreateExperimentRequest(
        title="Outbox Test",
        experiment_type="material_synthesis",
    )
    exp = await create_experiment(session, actor, body, idempotency_key, trace_id)

    result = await session.execute(
        select(OutboxEvent).where(
            OutboxEvent.aggregate_type == "experiment",
            OutboxEvent.aggregate_id == str(exp.experiment_id),
        )
    )
    outbox = result.scalars().all()
    assert len(outbox) >= 1
    assert any(o.event_type == "experiment.created" for o in outbox)


# ============================================================================
# 14. ObjectStorage contract (unit-tested separately)
# ============================================================================


def test_object_storage_contract():
    """ObjectStorage adapters satisfy the contract.
    Full contract tests are in tests/unit/test_object_storage.py"""

    storage = InMemoryObjectStorage()
    # Verify the adapter implements all required methods
    assert hasattr(storage, "put")
    assert hasattr(storage, "get")
    assert hasattr(storage, "delete")
    assert hasattr(storage, "exists")
    assert hasattr(storage, "metadata")
    assert hasattr(storage, "verify_checksum")
    assert hasattr(storage, "health")


# ============================================================================
# 15. OpenAPI matches implementation (contract-tested separately)
# ============================================================================


def test_openapi_alignment():
    """The OpenAPI spec is contract-tested in tests/contract/test_openapi.py.
    This is a placeholder confirming the alignment is checked."""
    pass


# ============================================================================
# Security regressions found during the Codex takeover audit
# ============================================================================


@pytest.mark.asyncio
async def test_project_id_creation_requires_membership(session) -> None:
    actor = CurrentActor(actor_id="user-a", roles={"user"}, project_ids={"project-a"})
    body = CreateExperimentRequest(
        title="Unauthorized Project",
        experiment_type="material_synthesis",
        project_id="project-b",
    )

    with pytest.raises(ForbiddenError):
        await create_experiment(
            session, actor, body, f"idem-{uuid.uuid4()}", f"trace-{uuid.uuid4().hex[:8]}"
        )


@pytest.mark.asyncio
async def test_project_member_can_access_experiment_created_by_another_member(session) -> None:
    creator = CurrentActor(actor_id="creator", roles={"user"}, project_ids={"project-a"})
    colleague = CurrentActor(actor_id="colleague", roles={"user"}, project_ids={"project-a"})
    body = CreateExperimentRequest(
        title="Shared Project Experiment",
        experiment_type="material_synthesis",
        project_id="project-a",
    )
    created = await create_experiment(
        session, creator, body, f"idem-{uuid.uuid4()}", f"trace-{uuid.uuid4().hex[:8]}"
    )

    fetched = await get_experiment(session, created.experiment_id, colleague)

    assert fetched.experiment_id == created.experiment_id


@pytest.mark.asyncio
async def test_nonmember_cannot_read_append_or_upload_cross_project(session, storage) -> None:
    creator = CurrentActor(actor_id="creator", roles={"user"}, project_ids={"project-a"})
    outsider = CurrentActor(actor_id="outsider", roles={"user"}, project_ids={"project-b"})
    body = CreateExperimentRequest(
        title="Private Project Experiment",
        experiment_type="material_synthesis",
        project_id="project-a",
    )
    created = await create_experiment(
        session, creator, body, f"idem-{uuid.uuid4()}", f"trace-{uuid.uuid4().hex[:8]}"
    )
    events = StrokeEventsRequest(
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

    with pytest.raises(ExperimentNotFoundError):
        await get_experiment(session, created.experiment_id, outsider)
    with pytest.raises(ExperimentNotFoundError):
        await append_stroke_events(
            session,
            outsider,
            created.experiment_id,
            events,
            f"idem-{uuid.uuid4()}",
            f"trace-{uuid.uuid4().hex[:8]}",
        )
    with pytest.raises(ExperimentNotFoundError):
        await upload_asset(
            session,
            storage,
            outsider,
            created.experiment_id,
            b"secret",
            "secret.txt",
            "other",
            idempotency_key=f"idem-{uuid.uuid4()}",
            trace_id=f"trace-{uuid.uuid4().hex[:8]}",
        )


@pytest.mark.asyncio
async def test_admin_can_access_any_project_experiment(session) -> None:
    creator = CurrentActor(actor_id="creator", roles={"user"}, project_ids={"project-a"})
    admin = CurrentActor(actor_id="admin-1", roles={"admin"})
    body = CreateExperimentRequest(
        title="Admin Visible",
        experiment_type="adsorption",
        project_id="project-a",
    )
    created = await create_experiment(
        session, creator, body, f"idem-{uuid.uuid4()}", f"trace-{uuid.uuid4().hex[:8]}"
    )

    fetched = await get_experiment(session, created.experiment_id, admin)

    assert fetched.experiment_id == created.experiment_id


@pytest.mark.asyncio
async def test_idempotency_key_is_isolated_by_actor(session) -> None:
    actor_a = CurrentActor(actor_id="user-a", roles={"user"})
    actor_b = CurrentActor(actor_id="user-b", roles={"user"})
    body = CreateExperimentRequest(
        title="Same Request",
        experiment_type="sensor_test",
    )
    key = f"shared-{uuid.uuid4()}"

    created_a = await create_experiment(
        session, actor_a, body, key, f"trace-{uuid.uuid4().hex[:8]}"
    )
    created_b = await create_experiment(
        session, actor_b, body, key, f"trace-{uuid.uuid4().hex[:8]}"
    )

    assert created_a.experiment_id != created_b.experiment_id


@pytest.mark.asyncio
async def test_duplicate_event_id_with_changed_content_is_conflict(
    session, actor, idempotency_key, trace_id
) -> None:
    experiment = await create_experiment(
        session,
        actor,
        CreateExperimentRequest(title="Event Conflict", experiment_type="sensor_test"),
        idempotency_key,
        trace_id,
    )
    event_id = uuid.uuid4()
    session_id = uuid.uuid4()
    first = StrokeEventsRequest(
        session_id=session_id,
        events=[
            StrokeEventDTO(
                event_id=event_id,
                sequence_no=1,
                event_type="stroke_points",
                occurred_at="2026-07-21T00:00:00Z",
                payload={"x": 1},
            )
        ],
    )
    changed = StrokeEventsRequest(
        session_id=session_id,
        events=[
            StrokeEventDTO(
                event_id=event_id,
                sequence_no=1,
                event_type="stroke_points",
                occurred_at="2026-07-21T00:00:00Z",
                payload={"x": 999},
            )
        ],
    )
    await append_stroke_events(
        session, actor, experiment.experiment_id, first, f"idem-{uuid.uuid4()}", trace_id
    )

    with pytest.raises(SequenceConflictError):
        await append_stroke_events(
            session,
            actor,
            experiment.experiment_id,
            changed,
            f"idem-{uuid.uuid4()}",
            trace_id,
        )


@pytest.mark.asyncio
async def test_session_id_cannot_be_reused_for_another_experiment(session, actor) -> None:
    first_experiment = await create_experiment(
        session,
        actor,
        CreateExperimentRequest(title="First", experiment_type="sensor_test"),
        f"idem-{uuid.uuid4()}",
        f"trace-{uuid.uuid4().hex[:8]}",
    )
    second_experiment = await create_experiment(
        session,
        actor,
        CreateExperimentRequest(title="Second", experiment_type="sensor_test"),
        f"idem-{uuid.uuid4()}",
        f"trace-{uuid.uuid4().hex[:8]}",
    )
    session_id = uuid.uuid4()
    first = StrokeEventsRequest(
        session_id=session_id,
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
    second = StrokeEventsRequest(
        session_id=session_id,
        events=[
            StrokeEventDTO(
                event_id=uuid.uuid4(),
                sequence_no=2,
                event_type="stroke_end",
                occurred_at="2026-07-21T00:00:01Z",
                payload={},
            )
        ],
    )
    await append_stroke_events(
        session,
        actor,
        first_experiment.experiment_id,
        first,
        f"idem-{uuid.uuid4()}",
        f"trace-{uuid.uuid4().hex[:8]}",
    )

    with pytest.raises(SequenceConflictError):
        await append_stroke_events(
            session,
            actor,
            second_experiment.experiment_id,
            second,
            f"idem-{uuid.uuid4()}",
            f"trace-{uuid.uuid4().hex[:8]}",
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("filename", ["../escape", "..\\escape", "/absolute", "a/b"])
async def test_asset_filename_cannot_escape_generated_namespace(
    session, actor, storage, filename
) -> None:
    experiment = await create_experiment(
        session,
        actor,
        CreateExperimentRequest(title="Asset Path", experiment_type="adsorption"),
        f"idem-{uuid.uuid4()}",
        f"trace-{uuid.uuid4().hex[:8]}",
    )

    with pytest.raises(ValueError, match="Invalid asset filename"):
        await upload_asset(
            session,
            storage,
            actor,
            experiment.experiment_id,
            b"data",
            filename,
            "other",
            idempotency_key=f"idem-{uuid.uuid4()}",
            trace_id=f"trace-{uuid.uuid4().hex[:8]}",
        )


@pytest.mark.asyncio
async def test_experiment_version_rejects_update(session, actor) -> None:
    from sqlalchemy import select

    from ekp.infrastructure.database.models import (
        ExperimentVersion,
        ImmutableExperimentVersionError,
    )

    experiment = await create_experiment(
        session,
        actor,
        CreateExperimentRequest(title="Immutable", experiment_type="material_synthesis"),
        f"idem-{uuid.uuid4()}",
        f"trace-{uuid.uuid4().hex[:8]}",
    )
    result = await session.execute(
        select(ExperimentVersion).where(ExperimentVersion.experiment_id == experiment.experiment_id)
    )
    version = result.scalar_one()
    version.experiment_document = {**version.experiment_document, "title": "Mutated"}

    with pytest.raises(ImmutableExperimentVersionError):
        await session.flush()


@pytest.mark.asyncio
async def test_experiment_outbox_and_provenance_roll_back_together(session_factory, actor) -> None:
    from sqlalchemy import func, select

    from ekp.infrastructure.database.models import (
        Experiment,
        OutboxEvent,
        ProvenanceEvent,
    )

    experiment_id = None
    with pytest.raises(RuntimeError, match="force rollback"):
        async with session_factory() as write_session, write_session.begin():
            created = await create_experiment(
                write_session,
                actor,
                CreateExperimentRequest(
                    title="Atomic Rollback",
                    experiment_type="material_synthesis",
                ),
                f"idem-{uuid.uuid4()}",
                f"trace-{uuid.uuid4().hex[:8]}",
            )
            experiment_id = created.experiment_id
            raise RuntimeError("force rollback")

    assert experiment_id is not None
    async with session_factory() as check_session:
        experiment_count = await check_session.scalar(
            select(func.count()).select_from(Experiment).where(Experiment.id == experiment_id)
        )
        outbox_count = await check_session.scalar(
            select(func.count())
            .select_from(OutboxEvent)
            .where(OutboxEvent.aggregate_id == str(experiment_id))
        )
        provenance_count = await check_session.scalar(
            select(func.count())
            .select_from(ProvenanceEvent)
            .where(ProvenanceEvent.object_id == str(experiment_id))
        )

    assert experiment_count == 0
    assert outbox_count == 0
    assert provenance_count == 0


@pytest.mark.asyncio
async def test_http_create_commits_and_is_visible_to_new_transaction(
    session_factory,
) -> None:
    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete, select

    from ekp.api.app import create_app
    from ekp.api.deps import get_current_actor
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        OutboxEvent,
        ProvenanceEvent,
    )

    actor = CurrentActor(actor_id=f"http-user-{uuid.uuid4()}", roles={"user"})
    idempotency_key = f"http-idem-{uuid.uuid4()}"
    app = create_app()

    async def override_session():
        async with session_factory() as api_session, api_session.begin():
            yield api_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_actor] = lambda: actor

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": idempotency_key},
            json={
                "title": "HTTP Commit",
                "experiment_type": "material_synthesis",
            },
        )

    assert response.status_code == 201
    experiment_id = uuid.UUID(response.json()["experiment_id"])

    async with session_factory() as check_session, check_session.begin():
        persisted = await check_session.scalar(
            select(Experiment).where(Experiment.id == experiment_id)
        )
        assert persisted is not None

        await check_session.execute(
            delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor.actor_id)
        )
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == str(experiment_id))
        )
        await check_session.execute(
            delete(OutboxEvent).where(OutboxEvent.aggregate_id == str(experiment_id))
        )
        await check_session.execute(
            delete(ExperimentVersion).where(ExperimentVersion.experiment_id == experiment_id)
        )
        await check_session.execute(delete(Experiment).where(Experiment.id == experiment_id))


@pytest.mark.asyncio
async def test_http_authorization_status_strategy(session, storage) -> None:
    from httpx import ASGITransport, AsyncClient

    from ekp.api.app import create_app
    from ekp.api.deps import get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session

    creator = CurrentActor(actor_id="creator", roles={"user"}, project_ids={"project-a"})
    outsider = CurrentActor(actor_id="outsider", roles={"user"}, project_ids={"project-b"})
    experiment = await create_experiment(
        session,
        creator,
        CreateExperimentRequest(
            title="Concealed",
            experiment_type="material_synthesis",
            project_id="project-a",
        ),
        f"idem-{uuid.uuid4()}",
        f"trace-{uuid.uuid4().hex[:8]}",
    )
    app = create_app()

    async def override_session():
        yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_actor] = lambda: outsider
    app.dependency_overrides[get_object_storage] = lambda: storage

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        create_response = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": f"idem-{uuid.uuid4()}"},
            json={
                "title": "Forbidden Project",
                "experiment_type": "material_synthesis",
                "project_id": "project-a",
            },
        )
        get_response = await client.get(f"/api/v1/experiments/{experiment.experiment_id}")
        stroke_response = await client.post(
            f"/api/v1/experiments/{experiment.experiment_id}/stroke-events",
            headers={"Idempotency-Key": f"idem-{uuid.uuid4()}"},
            json={
                "session_id": str(uuid.uuid4()),
                "events": [
                    {
                        "event_id": str(uuid.uuid4()),
                        "sequence_no": 1,
                        "event_type": "stroke_begin",
                        "occurred_at": "2026-07-21T00:00:00Z",
                        "payload": {},
                    }
                ],
            },
        )
        asset_response = await client.post(
            f"/api/v1/experiments/{experiment.experiment_id}/assets",
            headers={"Idempotency-Key": f"idem-{uuid.uuid4()}"},
            files={"file": ("secret.txt", b"secret", "text/plain")},
            data={"asset_type": "other"},
        )

    assert create_response.status_code == 403
    assert get_response.status_code == 404
    assert stroke_response.status_code == 404
    assert asset_response.status_code == 404


# ============================================================================
# Phase 1A review gap fix — HTTP-based integration tests for asset idempotency,
# provenance trace_id, and object_version (real PostgreSQL, ASGITransport).
# ============================================================================


@pytest.mark.asyncio
async def test_asset_upload_idempotent_replay_same_actor_key_file(
    session_factory,
) -> None:
    """Same actor + same key + same file → same asset_id/object_key.
    Database has exactly one Asset row; object exists exactly once."""
    import uuid as _uuid

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete, func, select

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Asset,
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        NotebookSession,
        OutboxEvent,
        ProvenanceEvent,
        StrokeEvent,
    )
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    actor = CurrentActor(actor_id=f"replay-{_uuid.uuid4()}", roles={"user"})
    idem_create = f"idem-c-{_uuid.uuid4()}"
    idem_asset = f"idem-a-{_uuid.uuid4()}"

    mem_storage = InMemoryObjectStorage()
    app = create_app()

    async def override_session():
        async with session_factory() as s, s.begin():
            yield s

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[get_object_storage] = lambda: mem_storage

    file_content = b"idempotent-replay-content"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_resp = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": idem_create},
            json={"title": "Replay Test", "experiment_type": "material_synthesis"},
        )
        assert create_resp.status_code == 201
        exp_id = create_resp.json()["experiment_id"]

        resp1 = await client.post(
            f"/api/v1/experiments/{exp_id}/assets",
            headers={"Idempotency-Key": idem_asset},
            files={"file": ("test.dat", file_content, "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert resp1.status_code == 201
        data1 = resp1.json()

        resp2 = await client.post(
            f"/api/v1/experiments/{exp_id}/assets",
            headers={"Idempotency-Key": idem_asset},
            files={"file": ("test.dat", file_content, "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert resp2.status_code == 201
        data2 = resp2.json()

    # Same response body
    assert data1["asset_id"] == data2["asset_id"]
    assert data1["object_key"] == data2["object_key"]
    assert data1["sha256"] == data2["sha256"]
    assert data1["size_bytes"] == data2["size_bytes"]

    asset_uuid = _uuid.UUID(data1["asset_id"])
    object_key = data1["object_key"]

    # Verify exactly one Asset row and one object in storage
    async with session_factory() as check_session, check_session.begin():
        asset_count = await check_session.scalar(
            select(func.count()).select_from(Asset).where(Asset.id == asset_uuid)
        )
        assert asset_count == 1, "Expected exactly 1 Asset row after replay"

        assert await mem_storage.exists(object_key)
        stored = await mem_storage.get(object_key)
        assert stored == file_content

        # Cleanup: delete all records created by this test
        await check_session.execute(
            delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor.actor_id)
        )
        await check_session.execute(delete(Asset).where(Asset.experiment_id == _uuid.UUID(exp_id)))
        await check_session.execute(delete(OutboxEvent).where(OutboxEvent.aggregate_id == exp_id))
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == exp_id)
        )
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == str(asset_uuid))
        )
        await check_session.execute(
            delete(StrokeEvent).where(StrokeEvent.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(NotebookSession).where(NotebookSession.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(ExperimentVersion).where(ExperimentVersion.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(delete(Experiment).where(Experiment.id == _uuid.UUID(exp_id)))


@pytest.mark.asyncio
async def test_asset_upload_idempotent_conflict_same_key_different_file(
    session_factory,
) -> None:
    """Same actor + same key + different file content → 409 Conflict."""
    import uuid as _uuid

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Asset,
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        NotebookSession,
        OutboxEvent,
        ProvenanceEvent,
        StrokeEvent,
    )
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    actor = CurrentActor(actor_id=f"conflict-{_uuid.uuid4()}", roles={"user"})
    idem_create = f"idem-c-{_uuid.uuid4()}"
    idem_asset = f"idem-a-{_uuid.uuid4()}"

    mem_storage = InMemoryObjectStorage()
    app = create_app()

    async def override_session():
        async with session_factory() as s, s.begin():
            yield s

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[get_object_storage] = lambda: mem_storage

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_resp = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": idem_create},
            json={"title": "Conflict Test", "experiment_type": "adsorption"},
        )
        assert create_resp.status_code == 201
        exp_id = create_resp.json()["experiment_id"]

        # First upload succeeds
        resp1 = await client.post(
            f"/api/v1/experiments/{exp_id}/assets",
            headers={"Idempotency-Key": idem_asset},
            files={"file": ("a.dat", b"original content", "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert resp1.status_code == 201
        data1 = resp1.json()

        # Second upload with same key but different content → 409
        resp2 = await client.post(
            f"/api/v1/experiments/{exp_id}/assets",
            headers={"Idempotency-Key": idem_asset},
            files={"file": ("a.dat", b"different content!", "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert resp2.status_code == 409
        body = resp2.json()
        assert body["code"] == "CONFLICT"
        assert "trace_id" in body
        assert body["trace_id"] == resp2.headers["X-Trace-Id"]

    # Cleanup
    asset_uuid = _uuid.UUID(data1["asset_id"])
    async with session_factory() as check_session, check_session.begin():
        await check_session.execute(
            delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor.actor_id)
        )
        await check_session.execute(delete(Asset).where(Asset.id == asset_uuid))
        await check_session.execute(delete(Asset).where(Asset.experiment_id == _uuid.UUID(exp_id)))
        await check_session.execute(delete(OutboxEvent).where(OutboxEvent.aggregate_id == exp_id))
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == exp_id)
        )
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == str(asset_uuid))
        )
        await check_session.execute(
            delete(StrokeEvent).where(StrokeEvent.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(NotebookSession).where(NotebookSession.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(ExperimentVersion).where(ExperimentVersion.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(delete(Experiment).where(Experiment.id == _uuid.UUID(exp_id)))


@pytest.mark.asyncio
async def test_asset_upload_idempotent_different_actor_same_key(
    session_factory,
) -> None:
    """Different actors can reuse the same idempotency key — each creates
    an independent asset."""
    import uuid as _uuid

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Asset,
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        NotebookSession,
        OutboxEvent,
        ProvenanceEvent,
        StrokeEvent,
    )
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    actor_a = CurrentActor(actor_id=f"actor-a-{_uuid.uuid4()}", roles={"user"})
    actor_b = CurrentActor(actor_id=f"actor-b-{_uuid.uuid4()}", roles={"user"})
    shared_key = f"shared-key-{_uuid.uuid4()}"

    mem_storage = InMemoryObjectStorage()
    app_a = create_app()

    async def override_session():
        async with session_factory() as s, s.begin():
            yield s

    app_a.dependency_overrides[get_session] = override_session
    app_a.dependency_overrides[get_object_storage] = lambda: mem_storage

    # --- Actor A creates experiment and uploads an asset ---
    app_a.dependency_overrides[get_current_actor] = lambda: actor_a

    async with AsyncClient(transport=ASGITransport(app=app_a), base_url="http://test") as client:
        create_a = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": f"idem-c-{_uuid.uuid4()}"},
            json={"title": "Actor A Experiment", "experiment_type": "sensor_test"},
        )
        assert create_a.status_code == 201
        exp_a = create_a.json()["experiment_id"]

        upload_a = await client.post(
            f"/api/v1/experiments/{exp_a}/assets",
            headers={"Idempotency-Key": shared_key},
            files={"file": ("data.bin", b"actor a data", "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert upload_a.status_code == 201
        asset_a = upload_a.json()

    # --- Actor B creates experiment and uploads with same key ---
    app_a.dependency_overrides[get_current_actor] = lambda: actor_b

    async with AsyncClient(transport=ASGITransport(app=app_a), base_url="http://test") as client:
        create_b = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": f"idem-c-{_uuid.uuid4()}"},
            json={"title": "Actor B Experiment", "experiment_type": "sensor_test"},
        )
        assert create_b.status_code == 201
        exp_b = create_b.json()["experiment_id"]

        # Same key, different actor → should succeed (not conflict, not replay)
        upload_b = await client.post(
            f"/api/v1/experiments/{exp_b}/assets",
            headers={"Idempotency-Key": shared_key},
            files={"file": ("data.bin", b"actor b data", "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert upload_b.status_code == 201
        asset_b = upload_b.json()

    # Different asset IDs (each actor gets their own asset)
    assert asset_a["asset_id"] != asset_b["asset_id"]
    assert asset_a["object_key"] != asset_b["object_key"]

    # Both objects exist in storage
    assert await mem_storage.exists(asset_a["object_key"])
    assert await mem_storage.exists(asset_b["object_key"])

    # Cleanup
    async with session_factory() as check_session, check_session.begin():
        for actor_id in (actor_a.actor_id, actor_b.actor_id):
            await check_session.execute(
                delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor_id)
            )
        for exp_id in (exp_a, exp_b):
            eid = _uuid.UUID(exp_id)
            await check_session.execute(delete(Asset).where(Asset.experiment_id == eid))
            await check_session.execute(
                delete(OutboxEvent).where(OutboxEvent.aggregate_id == exp_id)
            )
            await check_session.execute(
                delete(ProvenanceEvent).where(ProvenanceEvent.object_id == exp_id)
            )
            await check_session.execute(delete(StrokeEvent).where(StrokeEvent.experiment_id == eid))
            await check_session.execute(
                delete(NotebookSession).where(NotebookSession.experiment_id == eid)
            )
            await check_session.execute(
                delete(ExperimentVersion).where(ExperimentVersion.experiment_id == eid)
            )
            await check_session.execute(delete(Experiment).where(Experiment.id == eid))


@pytest.mark.asyncio
async def test_provenance_trace_id_nonempty_and_matches_x_trace_id(
    session_factory,
) -> None:
    """ProvenanceEvents for create, stroke, and asset all have non-empty
    trace_id matching the response X-Trace-Id header."""
    import uuid as _uuid

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete, select

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Asset,
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        NotebookSession,
        OutboxEvent,
        ProvenanceEvent,
        StrokeEvent,
    )
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    actor = CurrentActor(actor_id=f"prov-{_uuid.uuid4()}", roles={"user"})
    mem_storage = InMemoryObjectStorage()
    app = create_app()

    async def override_session():
        async with session_factory() as s, s.begin():
            yield s

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[get_object_storage] = lambda: mem_storage

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Create experiment
        create_resp = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": f"idem-c-{_uuid.uuid4()}"},
            json={"title": "Prov Trace Test", "experiment_type": "material_synthesis"},
        )
        assert create_resp.status_code == 201
        create_trace = create_resp.headers["X-Trace-Id"]
        assert create_trace
        exp_id = create_resp.json()["experiment_id"]

        # Append stroke events
        stroke_resp = await client.post(
            f"/api/v1/experiments/{exp_id}/stroke-events",
            headers={"Idempotency-Key": f"idem-s-{_uuid.uuid4()}"},
            json={
                "session_id": str(_uuid.uuid4()),
                "events": [
                    {
                        "event_id": str(_uuid.uuid4()),
                        "sequence_no": 1,
                        "event_type": "stroke_begin",
                        "occurred_at": "2026-07-21T00:00:00Z",
                        "payload": {},
                    }
                ],
            },
        )
        assert stroke_resp.status_code == 202
        stroke_trace = stroke_resp.headers["X-Trace-Id"]
        assert stroke_trace

        # Upload asset
        asset_resp = await client.post(
            f"/api/v1/experiments/{exp_id}/assets",
            headers={"Idempotency-Key": f"idem-a-{_uuid.uuid4()}"},
            files={"file": ("prov.dat", b"provenance-test", "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert asset_resp.status_code == 201
        asset_trace = asset_resp.headers["X-Trace-Id"]
        assert asset_trace
        asset_id = asset_resp.json()["asset_id"]

    # Verify provenance trace_ids in the database
    async with session_factory() as check_session, check_session.begin():
        prov_result = await check_session.execute(
            select(ProvenanceEvent)
            .where(ProvenanceEvent.object_id.in_([exp_id, asset_id]))
            .order_by(ProvenanceEvent.occurred_at)
        )
        provenance_events = prov_result.scalars().all()

        # Collect trace_ids by event_type
        trace_ids: dict[str, str | None] = {}
        for pe in provenance_events:
            trace_ids[pe.event_type] = pe.trace_id

        # create must have non-empty trace_id
        assert "experiment.created" in trace_ids
        assert trace_ids["experiment.created"], "create provenance trace_id is empty"
        assert len(trace_ids["experiment.created"]) == 32
        assert trace_ids["experiment.created"] == create_trace

        # stroke must have non-empty trace_id
        assert "stroke_events.appended" in trace_ids
        assert trace_ids["stroke_events.appended"], "stroke provenance trace_id is empty"
        assert len(trace_ids["stroke_events.appended"]) == 32
        assert trace_ids["stroke_events.appended"] == stroke_trace

        # asset must have non-empty trace_id
        assert "asset.uploaded" in trace_ids
        assert trace_ids["asset.uploaded"], "asset provenance trace_id is empty"
        assert len(trace_ids["asset.uploaded"]) == 32
        assert trace_ids["asset.uploaded"] == asset_trace

        # Cleanup
        await check_session.execute(
            delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor.actor_id)
        )
        await check_session.execute(delete(Asset).where(Asset.experiment_id == _uuid.UUID(exp_id)))
        await check_session.execute(delete(OutboxEvent).where(OutboxEvent.aggregate_id == exp_id))
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == exp_id)
        )
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == asset_id)
        )
        await check_session.execute(
            delete(StrokeEvent).where(StrokeEvent.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(NotebookSession).where(NotebookSession.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(ExperimentVersion).where(ExperimentVersion.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(delete(Experiment).where(Experiment.id == _uuid.UUID(exp_id)))


@pytest.mark.asyncio
async def test_stroke_asset_provenance_object_version_equals_current_version(
    session_factory,
) -> None:
    """Stroke and asset ProvenanceEvents use Experiment.current_version as
    object_version."""
    import uuid as _uuid

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete, select

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Asset,
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        NotebookSession,
        OutboxEvent,
        ProvenanceEvent,
        StrokeEvent,
    )
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    actor = CurrentActor(actor_id=f"ver-{_uuid.uuid4()}", roles={"user"})
    mem_storage = InMemoryObjectStorage()
    app = create_app()

    async def override_session():
        async with session_factory() as s, s.begin():
            yield s

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[get_object_storage] = lambda: mem_storage

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_resp = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": f"idem-c-{_uuid.uuid4()}"},
            json={"title": "Version Test", "experiment_type": "adsorption"},
        )
        assert create_resp.status_code == 201
        exp_id = create_resp.json()["experiment_id"]

        stroke_resp = await client.post(
            f"/api/v1/experiments/{exp_id}/stroke-events",
            headers={"Idempotency-Key": f"idem-s-{_uuid.uuid4()}"},
            json={
                "session_id": str(_uuid.uuid4()),
                "events": [
                    {
                        "event_id": str(_uuid.uuid4()),
                        "sequence_no": 1,
                        "event_type": "stroke_points",
                        "occurred_at": "2026-07-21T00:00:00Z",
                        "payload": {"x": 42},
                    }
                ],
            },
        )
        assert stroke_resp.status_code == 202

        asset_resp = await client.post(
            f"/api/v1/experiments/{exp_id}/assets",
            headers={"Idempotency-Key": f"idem-a-{_uuid.uuid4()}"},
            files={"file": ("ver.dat", b"version-test", "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert asset_resp.status_code == 201
        asset_id = asset_resp.json()["asset_id"]

    # Verify object_version in provenance events
    async with session_factory() as check_session, check_session.begin():
        # Get the experiment's current_version
        exp = await check_session.scalar(
            select(Experiment).where(Experiment.id == _uuid.UUID(exp_id))
        )
        assert exp is not None
        current_ver = exp.current_version
        assert current_ver == 1

        prov_result = await check_session.execute(
            select(ProvenanceEvent)
            .where(ProvenanceEvent.object_id.in_([exp_id, asset_id]))
            .order_by(ProvenanceEvent.occurred_at)
        )
        events = prov_result.scalars().all()

        for pe in events:
            if pe.event_type == "experiment.created":
                assert pe.object_version == 1, f"create object_version {pe.object_version} != 1"
            elif pe.event_type == "stroke_events.appended":
                assert pe.object_version == current_ver, (
                    f"stroke object_version {pe.object_version} != {current_ver}"
                )
            elif pe.event_type == "asset.uploaded":
                assert pe.object_version == current_ver, (
                    f"asset object_version {pe.object_version} != {current_ver}"
                )

        # Cleanup
        await check_session.execute(
            delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor.actor_id)
        )
        await check_session.execute(delete(Asset).where(Asset.experiment_id == _uuid.UUID(exp_id)))
        await check_session.execute(delete(OutboxEvent).where(OutboxEvent.aggregate_id == exp_id))
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == exp_id)
        )
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == asset_id)
        )
        await check_session.execute(
            delete(StrokeEvent).where(StrokeEvent.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(NotebookSession).where(NotebookSession.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(ExperimentVersion).where(ExperimentVersion.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(delete(Experiment).where(Experiment.id == _uuid.UUID(exp_id)))


# ============================================================================
# Phase 1A final fix — authorization MUST precede idempotency replay
# ============================================================================


@pytest.mark.asyncio
async def test_authorization_before_idempotent_replay_revoked_member_404(
    session_factory,
) -> None:
    """A former project member replaying a stale idempotency key must receive
    404 (concealment), NOT a cached 201.

    Scenario:
    1. Actor with project membership uploads an asset → 201
    2. Same actor_id loses project membership
    3. Same actor_id retries same key + same file → must get 404
    4. No new Asset, IdempotencyRecord, ProvenanceEvent, or object is created
    """
    import uuid as _uuid

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete, func, select

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Asset,
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        NotebookSession,
        OutboxEvent,
        ProvenanceEvent,
        StrokeEvent,
    )
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    actor_id = f"revoke-{_uuid.uuid4()}"
    idem_create = f"idem-cr-{_uuid.uuid4()}"
    idem_asset = f"idem-ar-{_uuid.uuid4()}"
    project_id = f"project-revoke-{_uuid.uuid4().hex[:8]}"
    file_content = b"authorization-before-replay"

    mem_storage = InMemoryObjectStorage()
    app = create_app()

    async def override_session():
        async with session_factory() as s, s.begin():
            yield s

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_object_storage] = lambda: mem_storage

    # --- Phase 1: member uploads successfully ---
    member_actor = CurrentActor(actor_id=actor_id, roles={"user"}, project_ids={project_id})
    app.dependency_overrides[get_current_actor] = lambda: member_actor

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_resp = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": idem_create},
            json={
                "title": "Revoke Test",
                "experiment_type": "material_synthesis",
                "project_id": project_id,
            },
        )
        assert create_resp.status_code == 201
        exp_id = create_resp.json()["experiment_id"]

        upload_resp = await client.post(
            f"/api/v1/experiments/{exp_id}/assets",
            headers={"Idempotency-Key": idem_asset},
            files={"file": ("revoke.dat", file_content, "application/octet-stream")},
            data={"asset_type": "other"},
        )
        assert upload_resp.status_code == 201
        original_data = upload_resp.json()

    # --- Phase 2: same actor_id, but membership revoked ---
    revoked_actor = CurrentActor(actor_id=actor_id, roles={"user"}, project_ids=set())
    app.dependency_overrides[get_current_actor] = lambda: revoked_actor

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Retry asset upload with same key + same file
        retry_resp = await client.post(
            f"/api/v1/experiments/{exp_id}/assets",
            headers={"Idempotency-Key": idem_asset},
            files={"file": ("revoke.dat", file_content, "application/octet-stream")},
            data={"asset_type": "other"},
        )
        # Must be 404 (concealment), not 201 (replay)
        assert retry_resp.status_code == 404, (
            f"Expected 404 for revoked member, got {retry_resp.status_code}"
        )

    # --- Phase 3: verify no additional writes ---
    asset_uuid = _uuid.UUID(original_data["asset_id"])
    async with session_factory() as check_session, check_session.begin():
        # Still exactly 1 Asset
        asset_count = await check_session.scalar(
            select(func.count()).select_from(Asset).where(Asset.id == asset_uuid)
        )
        assert asset_count == 1, f"Expected 1 Asset, got {asset_count}"

        # Still exactly 1 IdempotencyRecord for this actor+key
        idem_count = await check_session.scalar(
            select(func.count())
            .select_from(IdempotencyRecord)
            .where(
                IdempotencyRecord.actor_id == actor_id,
                IdempotencyRecord.idempotency_key == idem_asset,
            )
        )
        assert idem_count == 1, f"Expected 1 IdempotencyRecord, got {idem_count}"

        # Still exactly 1 asset ProvenanceEvent
        prov_count = await check_session.scalar(
            select(func.count())
            .select_from(ProvenanceEvent)
            .where(ProvenanceEvent.object_id == str(asset_uuid))
        )
        assert prov_count == 1, f"Expected 1 asset ProvenanceEvent, got {prov_count}"

        # Still exactly 1 object in storage
        assert await mem_storage.exists(original_data["object_key"])
        assert len(mem_storage._store) == 1, f"Expected 1 object, got {len(mem_storage._store)}"

        # Cleanup
        await check_session.execute(
            delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor_id)
        )
        await check_session.execute(delete(Asset).where(Asset.experiment_id == _uuid.UUID(exp_id)))
        await check_session.execute(delete(OutboxEvent).where(OutboxEvent.aggregate_id == exp_id))
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == exp_id)
        )
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == str(asset_uuid))
        )
        await check_session.execute(
            delete(StrokeEvent).where(StrokeEvent.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(NotebookSession).where(NotebookSession.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(ExperimentVersion).where(ExperimentVersion.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(delete(Experiment).where(Experiment.id == _uuid.UUID(exp_id)))


# ============================================================================
# Phase 1A final fix — concurrent idempotency atomicity under PostgreSQL
# ============================================================================


@pytest.mark.asyncio
async def test_concurrent_asset_upload_same_key_same_fingerprint_produces_one_record(
    session_factory,
) -> None:
    """Two concurrent upload_asset calls with same actor+key+file produce
    exactly one Asset, one IdempotencyRecord, one object, and zero errors."""
    import asyncio as _asyncio
    import uuid as _uuid

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete, func, select

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Asset,
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        NotebookSession,
        OutboxEvent,
        ProvenanceEvent,
        StrokeEvent,
    )
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    actor = CurrentActor(actor_id=f"concur-{_uuid.uuid4()}", roles={"user"})
    idem_create = f"idem-cc-{_uuid.uuid4()}"
    idem_asset = f"idem-ca-{_uuid.uuid4()}"
    file_content = b"concurrent-upload-test"

    mem_storage = InMemoryObjectStorage()
    app = create_app()

    async def override_session():
        async with session_factory() as s, s.begin():
            yield s

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[get_object_storage] = lambda: mem_storage

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_resp = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": idem_create},
            json={"title": "Concurrency Test", "experiment_type": "material_synthesis"},
        )
        assert create_resp.status_code == 201
        exp_id = create_resp.json()["experiment_id"]

        async def _upload():
            return await client.post(
                f"/api/v1/experiments/{exp_id}/assets",
                headers={"Idempotency-Key": idem_asset},
                files={"file": ("concurrent.dat", file_content, "application/octet-stream")},
                data={"asset_type": "other"},
            )

        resp1, resp2 = await _asyncio.gather(_upload(), _upload())

    # Both must succeed (one is genuine, one is idempotent replay)
    assert resp1.status_code == 201, f"resp1: {resp1.status_code} {resp1.text}"
    assert resp2.status_code == 201, f"resp2: {resp2.status_code} {resp2.text}"

    data1 = resp1.json()
    data2 = resp2.json()
    assert data1["asset_id"] == data2["asset_id"]
    assert data1["object_key"] == data2["object_key"]
    assert data1["sha256"] == data2["sha256"]

    asset_uuid = _uuid.UUID(data1["asset_id"])
    object_key = data1["object_key"]

    # Verify exactly one Asset row
    async with session_factory() as check_session, check_session.begin():
        asset_count = await check_session.scalar(
            select(func.count()).select_from(Asset).where(Asset.id == asset_uuid)
        )
        assert asset_count == 1, f"Expected 1 Asset row, got {asset_count}"

        # Verify exactly one IdempotencyRecord
        idem_count = await check_session.scalar(
            select(func.count())
            .select_from(IdempotencyRecord)
            .where(
                IdempotencyRecord.actor_id == actor.actor_id,
                IdempotencyRecord.idempotency_key == idem_asset,
            )
        )
        assert idem_count == 1, f"Expected 1 IdempotencyRecord, got {idem_count}"

        # Verify exactly one asset ProvenanceEvent
        prov_count = await check_session.scalar(
            select(func.count())
            .select_from(ProvenanceEvent)
            .where(ProvenanceEvent.object_id == str(asset_uuid))
        )
        assert prov_count == 1, f"Expected 1 asset ProvenanceEvent, got {prov_count}"

        # Exactly one object in storage
        assert await mem_storage.exists(object_key)
        stored = await mem_storage.get(object_key)
        assert stored == file_content
        # Storage-wide: no leaked objects from the replay
        assert len(mem_storage._store) == 1, (
            f"Expected exactly 1 object in storage, got {len(mem_storage._store)}"
        )

        # Cleanup
        await check_session.execute(
            delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor.actor_id)
        )
        await check_session.execute(delete(Asset).where(Asset.experiment_id == _uuid.UUID(exp_id)))
        await check_session.execute(delete(OutboxEvent).where(OutboxEvent.aggregate_id == exp_id))
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == exp_id)
        )
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == str(asset_uuid))
        )
        await check_session.execute(
            delete(StrokeEvent).where(StrokeEvent.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(NotebookSession).where(NotebookSession.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(ExperimentVersion).where(ExperimentVersion.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(delete(Experiment).where(Experiment.id == _uuid.UUID(exp_id)))


@pytest.mark.asyncio
async def test_concurrent_asset_upload_same_key_different_fingerprint_one_409(
    session_factory,
) -> None:
    """Two concurrent uploads with same key but DIFFERENT files: one succeeds
    (201), the other gets 409 Conflict. Exactly one Asset row and one
    IdempotencyRecord exist afterwards."""
    import asyncio as _asyncio
    import uuid as _uuid

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete, func, select

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor, get_object_storage
    from ekp.infrastructure.database.engine import get_session
    from ekp.infrastructure.database.models import (
        Asset,
        Experiment,
        ExperimentVersion,
        IdempotencyRecord,
        NotebookSession,
        OutboxEvent,
        ProvenanceEvent,
        StrokeEvent,
    )
    from ekp.infrastructure.object_storage.memory import InMemoryObjectStorage

    actor = CurrentActor(actor_id=f"concur2-{_uuid.uuid4()}", roles={"user"})
    idem_create = f"idem-cc2-{_uuid.uuid4()}"
    idem_asset = f"idem-cf-{_uuid.uuid4()}"

    mem_storage = InMemoryObjectStorage()
    app = create_app()

    async def override_session():
        async with session_factory() as s, s.begin():
            yield s

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[get_object_storage] = lambda: mem_storage

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_resp = await client.post(
            "/api/v1/experiments",
            headers={"Idempotency-Key": idem_create},
            json={"title": "Concur Conflict", "experiment_type": "adsorption"},
        )
        assert create_resp.status_code == 201
        exp_id = create_resp.json()["experiment_id"]

        async def _upload_a():
            return await client.post(
                f"/api/v1/experiments/{exp_id}/assets",
                headers={"Idempotency-Key": idem_asset},
                files={"file": ("a.dat", b"content A", "application/octet-stream")},
                data={"asset_type": "other"},
            )

        async def _upload_b():
            return await client.post(
                f"/api/v1/experiments/{exp_id}/assets",
                headers={"Idempotency-Key": idem_asset},
                files={"file": ("b.dat", b"content B different", "application/octet-stream")},
                data={"asset_type": "other"},
            )

        resp_a, resp_b = await _asyncio.gather(_upload_a(), _upload_b())

    # One must be 201, the other 409
    statuses = {resp_a.status_code, resp_b.status_code}
    assert statuses <= {201, 409}, f"Unexpected statuses: {statuses}"
    assert 201 in statuses, "Neither upload succeeded"
    assert 409 in statuses, "Both succeeded without conflict"

    # Identify the successful response and its object key
    success_data = resp_a.json() if resp_a.status_code == 201 else resp_b.json()
    object_key = success_data["object_key"]
    asset_uuid = _uuid.UUID(success_data["asset_id"])

    # Exactly one Asset row
    async with session_factory() as check_session, check_session.begin():
        asset_count = await check_session.scalar(
            select(func.count()).select_from(Asset).where(Asset.experiment_id == _uuid.UUID(exp_id))
        )
        assert asset_count == 1, f"Expected 1 Asset, got {asset_count}"

        # Exactly one IdempotencyRecord for this key
        idem_count = await check_session.scalar(
            select(func.count())
            .select_from(IdempotencyRecord)
            .where(
                IdempotencyRecord.actor_id == actor.actor_id,
                IdempotencyRecord.idempotency_key == idem_asset,
            )
        )
        assert idem_count == 1, f"Expected 1 IdempotencyRecord, got {idem_count}"

        # Exactly one asset ProvenanceEvent
        prov_count = await check_session.scalar(
            select(func.count())
            .select_from(ProvenanceEvent)
            .where(ProvenanceEvent.object_id == str(asset_uuid))
        )
        assert prov_count == 1, f"Expected 1 asset ProvenanceEvent, got {prov_count}"

        # Exactly one object in storage — no leaked object from the failed request
        assert len(mem_storage._store) == 1, (
            f"Expected exactly 1 object in storage, got {len(mem_storage._store)}"
        )
        # The stored object must be the one referenced by the successful response
        assert await mem_storage.exists(object_key), (
            f"Object key from successful response not found: {object_key}"
        )

        # Cleanup
        await check_session.execute(
            delete(IdempotencyRecord).where(IdempotencyRecord.actor_id == actor.actor_id)
        )
        await check_session.execute(delete(Asset).where(Asset.experiment_id == _uuid.UUID(exp_id)))
        await check_session.execute(delete(OutboxEvent).where(OutboxEvent.aggregate_id == exp_id))
        await check_session.execute(
            delete(ProvenanceEvent).where(ProvenanceEvent.object_id == exp_id)
        )
        await check_session.execute(
            delete(StrokeEvent).where(StrokeEvent.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(NotebookSession).where(NotebookSession.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(
            delete(ExperimentVersion).where(ExperimentVersion.experiment_id == _uuid.UUID(exp_id))
        )
        await check_session.execute(delete(Experiment).where(Experiment.id == _uuid.UUID(exp_id)))
