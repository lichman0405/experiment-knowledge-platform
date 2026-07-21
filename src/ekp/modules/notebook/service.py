"""Notebook service — business logic with transactions, idempotency, and provenance."""

import hashlib
import json
import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from ekp.api.deps import CurrentActor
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
from ekp.infrastructure.object_storage.base import ObjectStorage
from ekp.modules.notebook.schemas import (
    AssetSummary,
    AssetUploadResponse,
    CreateExperimentRequest,
    ExperimentResponse,
    StrokeEventsRequest,
    StrokeEventsResponse,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _hash_request(body: dict) -> str:
    """Deterministic hash of the request body for idempotency comparison."""
    raw = json.dumps(body, sort_keys=True, default=str).encode()
    return hashlib.sha256(raw).hexdigest()


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Idempotency helpers — atomic reservation via INSERT … ON CONFLICT DO NOTHING
# ---------------------------------------------------------------------------


async def _reserve_idempotency(
    session: AsyncSession,
    actor_id: str,
    idempotency_key: str,
    operation: str,
    body: dict,
) -> IdempotencyRecord | None:
    """Atomically reserve an idempotency slot.

    Uses PostgreSQL ``INSERT … ON CONFLICT DO NOTHING`` so that two concurrent
    transactions with the same composite key never both pass the check.
    The calling service must call :func:`_update_idempotency` after the
    business write succeeds to fill in the real response.

    Returns:
        ``None`` — this call acquired the slot; proceed with the operation.
        ``IdempotencyRecord`` — slot was already taken; replay or conflict.

    Raises:
        IdempotencyConflictError: same key, different request body hash.
    """
    request_hash = _hash_request(body)
    now = _utcnow()

    stmt = (
        pg_insert(IdempotencyRecord)
        .values(
            actor_id=actor_id,
            idempotency_key=idempotency_key,
            operation=operation,
            request_hash=request_hash,
            response_status=0,
            response_body=None,
            created_at=now,
        )
        .on_conflict_do_nothing(
            index_elements=["actor_id", "operation", "idempotency_key"],
        )
        .returning(IdempotencyRecord.actor_id)
    )

    result = await session.execute(stmt)
    if result.first() is not None:
        return None  # Slot reserved — caller must proceed

    # Slot was already taken — fetch and validate the existing record.
    fetch_result = await session.execute(
        select(IdempotencyRecord).where(
            IdempotencyRecord.actor_id == actor_id,
            IdempotencyRecord.operation == operation,
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
    )
    existing = fetch_result.scalar_one()

    if existing.request_hash != request_hash:
        raise IdempotencyConflictError(idempotency_key, existing.request_hash, request_hash)

    return existing


async def _update_idempotency(
    session: AsyncSession,
    actor_id: str,
    idempotency_key: str,
    operation: str,
    response_status: int,
    response_body: dict | None,
) -> None:
    """Fill the previously-reserved idempotency slot with the real response."""
    result = await session.execute(
        select(IdempotencyRecord).where(
            IdempotencyRecord.actor_id == actor_id,
            IdempotencyRecord.operation == operation,
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
    )
    record = result.scalar_one()
    record.response_status = response_status
    record.response_body = response_body


# ---------------------------------------------------------------------------
# Provenance helper
# ---------------------------------------------------------------------------


def _provenance(
    actor: CurrentActor,
    event_type: str,
    object_type: str,
    object_id: str,
    object_version: int | None = None,
    trace_id: str | None = None,
    details: dict | None = None,
) -> ProvenanceEvent:
    return ProvenanceEvent(
        event_type=event_type,
        actor_type="user" if "reviewer" in actor.roles or "user" in actor.roles else "service",
        actor_id=actor.actor_id,
        object_type=object_type,
        object_id=object_id,
        object_version=object_version,
        trace_id=trace_id,
        details=details,
    )


def _outbox(
    event_type: str,
    aggregate_type: str,
    aggregate_id: str,
    payload: dict,
) -> OutboxEvent:
    return OutboxEvent(
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        payload=payload,
    )


# ---------------------------------------------------------------------------
# Write context guard — required for every user-facing write operation
# ---------------------------------------------------------------------------


def _require_context(idempotency_key: str, trace_id: str) -> None:
    """Reject empty or whitespace-only idempotency_key / trace_id.

    HTTP layer already enforces ``min_length=1`` via FastAPI header validation,
    but direct service callers must not be able to silently bypass the check.
    """
    if not idempotency_key or not idempotency_key.strip():
        raise ValueError("idempotency_key must be non-empty")
    if not trace_id or not trace_id.strip():
        raise ValueError("trace_id must be non-empty")


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class IdempotencyConflictError(Exception):
    def __init__(self, key: str, existing_hash: str, new_hash: str) -> None:
        self.key = key
        self.existing_hash = existing_hash
        self.new_hash = new_hash
        super().__init__(f"Idempotency conflict for key {key}")


class ExperimentNotFoundError(Exception):
    pass


class ForbiddenError(Exception):
    """Raised when the actor lacks permission for the operation."""


class AssetOverwriteError(Exception):
    pass


class SequenceConflictError(Exception):
    pass


class OrphanedObjectError(Exception):
    """Raised when a failed database write also fails object cleanup."""


# ---------------------------------------------------------------------------
# Authorization helper
# ---------------------------------------------------------------------------


def _can_access_experiment(experiment: Experiment, actor: CurrentActor) -> bool:
    if actor.is_privileged:
        return True
    if experiment.project_id is None:
        return experiment.created_by == actor.actor_id
    return actor.can_access_project(experiment.project_id)


async def _get_authorized_experiment(
    session: AsyncSession,
    experiment_id: uuid.UUID,
    actor: CurrentActor,
) -> Experiment:
    """Load an accessible experiment, concealing inaccessible resource IDs."""
    result = await session.execute(select(Experiment).where(Experiment.id == experiment_id))
    exp = result.scalar_one_or_none()
    if exp is None or not _can_access_experiment(exp, actor):
        raise ExperimentNotFoundError(f"Experiment {experiment_id} not found")
    return exp


def _safe_asset_filename(filename: str) -> str:
    """Reject client filenames that can create nested or absolute object keys."""
    if (
        not filename
        or filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
        or "\x00" in filename
    ):
        raise ValueError(f"Invalid asset filename: {filename!r}")
    return filename


# ---------------------------------------------------------------------------
# Notebook Service
# ---------------------------------------------------------------------------


async def create_experiment(
    session: AsyncSession,
    actor: CurrentActor,
    body: CreateExperimentRequest,
    idempotency_key: str,
    trace_id: str,
) -> ExperimentResponse:
    """Create an experiment with version 1, provenance, and outbox in one transaction."""
    _require_context(idempotency_key, trace_id)

    request_dict = body.model_dump()

    if not actor.can_access_project(body.project_id):
        raise ForbiddenError(f"Actor {actor.actor_id} cannot create in this project")

    # Atomic idempotency reservation
    existing = await _reserve_idempotency(
        session,
        actor.actor_id,
        idempotency_key,
        "create_experiment",
        request_dict,
    )
    if existing is not None and existing.response_body:
        resp = ExperimentResponse(**existing.response_body)
        return resp

    exp_id = uuid.uuid4()
    now = _utcnow()

    # Create experiment
    experiment = Experiment(
        id=exp_id,
        experiment_type=body.experiment_type,
        title=body.title,
        project_id=body.project_id,
        current_version=1,
        status="draft",
        created_by=actor.actor_id,
        created_at=now,
        updated_at=now,
    )
    session.add(experiment)

    # Create version 1
    document = {
        "schema_version": "0.2.0",
        "experiment_id": str(exp_id),
        "version": 1,
        "experiment_type": body.experiment_type,
        "title": body.title,
        "project_id": body.project_id,
        "status": "draft",
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "fields": {},
        "steps": [],
        "observations": [],
        "assets": [],
        "suggestion_ids": [],
        "review": None,
    }
    version = ExperimentVersion(
        experiment_id=exp_id,
        version_number=1,
        experiment_document=document,
        created_by=actor.actor_id,
        source_type="api",
    )
    session.add(version)

    # Provenance
    session.add(
        _provenance(
            actor,
            "experiment.created",
            "experiment",
            str(exp_id),
            object_version=1,
            trace_id=trace_id,
        )
    )

    # Outbox
    session.add(
        _outbox(
            "experiment.created",
            "experiment",
            str(exp_id),
            {"experiment_id": str(exp_id), "version": 1, "title": body.title},
        )
    )

    await session.flush()

    response_data = {
        "experiment_id": str(exp_id),
        "version": 1,
        "title": body.title,
        "experiment_type": body.experiment_type,
        "status": "draft",
        "project_id": body.project_id,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "document": document,
        "assets": [],
    }

    # Update idempotency record with real response
    await _update_idempotency(
        session,
        actor.actor_id,
        idempotency_key,
        "create_experiment",
        201,
        response_data,
    )

    return ExperimentResponse(**response_data)


async def get_experiment(
    session: AsyncSession,
    experiment_id: uuid.UUID,
    actor: CurrentActor,
) -> ExperimentResponse:
    """Get experiment with current version and asset summary."""
    exp = await _get_authorized_experiment(session, experiment_id, actor)

    # Current version
    ver_result = await session.execute(
        select(ExperimentVersion)
        .where(
            ExperimentVersion.experiment_id == experiment_id,
            ExperimentVersion.version_number == exp.current_version,
        )
        .order_by(ExperimentVersion.created_at.desc())
        .limit(1)
    )
    version = ver_result.scalar_one_or_none()
    document = version.experiment_document if version else {}

    # Assets
    assets_result = await session.execute(select(Asset).where(Asset.experiment_id == experiment_id))
    assets = [
        AssetSummary(
            asset_id=a.id,
            asset_type=a.asset_type,
            object_key=a.object_key,
            sha256=a.sha256,
            size_bytes=a.size_bytes,
            mime_type=a.mime_type,
            created_at=a.created_at,
        )
        for a in assets_result.scalars().all()
    ]

    return ExperimentResponse(
        experiment_id=exp.id,
        version=exp.current_version,
        title=exp.title,
        experiment_type=exp.experiment_type,
        status=exp.status,
        project_id=exp.project_id,
        created_at=exp.created_at,
        updated_at=exp.updated_at,
        document=document,
        assets=assets,
    )


async def append_stroke_events(
    session: AsyncSession,
    actor: CurrentActor,
    experiment_id: uuid.UUID,
    body: StrokeEventsRequest,
    idempotency_key: str,
    trace_id: str,
) -> StrokeEventsResponse:
    """Append stroke events, mapping REST DTOs to canonical domain events."""
    _require_context(idempotency_key, trace_id)

    request_dict = {
        "experiment_id": str(experiment_id),
        **body.model_dump(mode="json"),
    }

    await _get_authorized_experiment(session, experiment_id, actor)

    # Atomic idempotency reservation
    existing = await _reserve_idempotency(
        session,
        actor.actor_id,
        idempotency_key,
        "append_stroke_events",
        request_dict,
    )
    if existing is not None and existing.response_body:
        return StrokeEventsResponse(**existing.response_body)

    accepted = 0
    duplicate = 0
    rejected = 0
    details: list[dict] = []

    session_result = await session.execute(
        select(NotebookSession).where(NotebookSession.session_id == body.session_id)
    )
    notebook_session = session_result.scalar_one_or_none()
    if notebook_session is None:
        session.add(
            NotebookSession(
                session_id=body.session_id,
                experiment_id=experiment_id,
                created_by=actor.actor_id,
            )
        )
    elif notebook_session.experiment_id != experiment_id:
        raise SequenceConflictError(f"Session {body.session_id} belongs to another experiment")

    for dto in body.events:
        # Map REST DTO → canonical domain event
        event_detail = {"event_id": str(dto.event_id), "status": "unknown"}

        # Check event_id uniqueness
        existing_event = await session.execute(
            select(StrokeEvent).where(StrokeEvent.event_id == dto.event_id)
        )
        event_record = existing_event.scalar_one_or_none()
        if event_record is not None:
            is_exact_replay = (
                event_record.experiment_id == experiment_id
                and event_record.session_id == body.session_id
                and event_record.sequence_no == dto.sequence_no
                and event_record.page_id == dto.page_id
                and event_record.event_type == dto.event_type
                and event_record.occurred_at == dto.occurred_at
                and event_record.payload == dto.payload
            )
            if not is_exact_replay:
                raise SequenceConflictError(
                    f"Event {dto.event_id} was replayed with different content"
                )
            duplicate += 1
            event_detail["status"] = "duplicate"
            details.append(event_detail)
            continue

        # Check session_id + sequence_no uniqueness
        existing_seq = await session.execute(
            select(StrokeEvent).where(
                StrokeEvent.session_id == body.session_id,
                StrokeEvent.sequence_no == dto.sequence_no,
            )
        )
        seq_record = existing_seq.scalar_one_or_none()
        if seq_record is not None:
            raise SequenceConflictError(
                f"Sequence {dto.sequence_no} is already used by event "
                f"{seq_record.event_id} in session {body.session_id}"
            )

        # Insert canonical domain event
        event = StrokeEvent(
            event_id=dto.event_id,
            experiment_id=experiment_id,
            session_id=body.session_id,
            sequence_no=dto.sequence_no,
            page_id=dto.page_id,
            event_type=dto.event_type,
            occurred_at=dto.occurred_at,
            payload=dto.payload,
        )
        session.add(event)
        accepted += 1
        event_detail["status"] = "accepted"
        details.append(event_detail)

    # Provenance for the batch
    if accepted > 0:
        # Use the experiment's current_version for object_version
        exp = await session.get(Experiment, experiment_id)
        object_version = exp.current_version if exp else None

        session.add(
            _provenance(
                actor,
                "stroke_events.appended",
                "experiment",
                str(experiment_id),
                object_version=object_version,
                trace_id=trace_id,
                details={"accepted": accepted, "duplicate": duplicate, "rejected": rejected},
            )
        )

    await session.flush()

    response = StrokeEventsResponse(
        accepted=accepted, duplicate=duplicate, rejected=rejected, details=details
    )
    response_dict = response.model_dump(mode="json")

    await _update_idempotency(
        session,
        actor.actor_id,
        idempotency_key,
        "append_stroke_events",
        202,
        response_dict,
    )

    return response


async def upload_asset(
    session: AsyncSession,
    storage: ObjectStorage,
    actor: CurrentActor,
    experiment_id: uuid.UUID,
    file_data: bytes,
    filename: str,
    asset_type: str,
    mime_type: str | None = None,
    *,
    idempotency_key: str,
    trace_id: str,
) -> AssetUploadResponse:
    """Upload an asset with SHA-256 verification. No overwrites.

    ``idempotency_key`` and ``trace_id`` are keyword-only and mandatory —
    direct service callers cannot silently bypass the checks.

    Idempotency (always active — caller must supply a non-empty key):
    - same actor+key+fingerprint → cached AssetUploadResponse, no new writes
    - same actor+key+different fingerprint → IdempotencyConflictError (409)
    - different actors may reuse the same key

    Authorization is checked *before* idempotent replay so that an actor who
    has lost project access cannot retrieve a cached response via a stale key.
    """
    _require_context(idempotency_key, trace_id)

    sha256_hash = hashlib.sha256(file_data).hexdigest()
    safe_filename = _safe_asset_filename(filename)

    # Build idempotency fingerprint
    fingerprint = {
        "experiment_id": str(experiment_id),
        "sha256": sha256_hash,
        "filename": safe_filename,
        "asset_type": asset_type,
        "mime_type": mime_type,
    }

    # Authorization MUST precede idempotency replay — a former member
    # replaying a stale key must receive 404, not a cached 201.
    await _get_authorized_experiment(session, experiment_id, actor)

    # Atomic idempotency reservation
    existing = await _reserve_idempotency(
        session,
        actor.actor_id,
        idempotency_key,
        "upload_asset",
        fingerprint,
    )
    if existing is not None and existing.response_body:
        return AssetUploadResponse(**existing.response_body)

    asset_id = uuid.uuid4()
    object_key = f"experiments/{experiment_id}/assets/{asset_id}/{safe_filename}"

    # Check object_key uniqueness
    existing = await session.execute(select(Asset).where(Asset.object_key == object_key))
    if existing.scalar_one_or_none() is not None:
        raise AssetOverwriteError(f"Asset already exists at key: {object_key}")

    # Store the object
    try:
        stored = await storage.put(object_key, file_data, mime_type=mime_type)
    except FileExistsError as err:
        raise AssetOverwriteError(f"Asset already exists at key: {object_key}") from err

    # Verify checksum
    if stored.sha256 != sha256_hash:
        # Compensation: delete the stored object
        try:
            await storage.delete(object_key)
        except Exception as cleanup_error:
            logger.exception(
                "orphaned_object_cleanup_failed",
                extra={"object_key": object_key, "experiment_id": str(experiment_id)},
            )
            raise OrphanedObjectError(
                f"Object {object_key} requires reconciliation"
            ) from cleanup_error
        raise ValueError(f"SHA-256 mismatch: stored={stored.sha256} computed={sha256_hash}")

    now = _utcnow()

    # Create asset record
    asset = Asset(
        id=asset_id,
        experiment_id=experiment_id,
        asset_type=asset_type,
        object_key=object_key,
        sha256=sha256_hash,
        size_bytes=stored.size_bytes,
        mime_type=mime_type,
        created_by=actor.actor_id,
        created_at=now,
    )
    session.add(asset)

    # Look up current experiment version for provenance
    exp_for_prov = await session.get(Experiment, experiment_id)
    object_version = exp_for_prov.current_version if exp_for_prov else None

    # Provenance
    session.add(
        _provenance(
            actor,
            "asset.uploaded",
            "asset",
            str(asset_id),
            object_version=object_version,
            trace_id=trace_id,
            details={"experiment_id": str(experiment_id), "object_key": object_key},
        )
    )

    try:
        await session.flush()
    except Exception as database_error:
        try:
            await storage.delete(object_key)
        except Exception as cleanup_error:
            logger.exception(
                "orphaned_object_cleanup_failed",
                extra={"object_key": object_key, "experiment_id": str(experiment_id)},
            )
            raise OrphanedObjectError(
                f"Object {object_key} requires reconciliation after database failure"
            ) from cleanup_error
        raise database_error

    response = AssetUploadResponse(
        asset_id=asset_id,
        experiment_id=experiment_id,
        asset_type=asset_type,
        object_key=object_key,
        sha256=sha256_hash,
        size_bytes=stored.size_bytes,
        mime_type=mime_type,
        created_at=now,
    )

    # Update idempotency record with real response
    response_dict = response.model_dump(mode="json")
    await _update_idempotency(
        session,
        actor.actor_id,
        idempotency_key,
        "upload_asset",
        201,
        response_dict,
    )

    return response
