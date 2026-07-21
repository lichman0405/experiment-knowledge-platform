"""Notebook API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from ekp.api.deps import (
    CurrentActor,
    ObjectStorage,
    get_current_actor,
    get_object_storage,
    get_trace_id,
)
from ekp.infrastructure.database.engine import get_session
from ekp.modules.notebook.schemas import (
    AssetUploadResponse,
    CreateExperimentRequest,
    ExperimentResponse,
    StrokeEventsRequest,
    StrokeEventsResponse,
)
from ekp.modules.notebook.service import (
    AssetOverwriteError,
    ExperimentNotFoundError,
    ForbiddenError,
    IdempotencyConflictError,
    OrphanedObjectError,
    SequenceConflictError,
    append_stroke_events,
    create_experiment,
    get_experiment,
    upload_asset,
)

router = APIRouter(prefix="/api/v1", tags=["notebook"])


def _validate_uuid(value: str, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as err:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid {field}: {value}",
        ) from err


# ---------------------------------------------------------------------------
# POST /experiments
# ---------------------------------------------------------------------------


@router.post("/experiments", status_code=201, response_model=ExperimentResponse)
async def create_experiment_endpoint(
    body: CreateExperimentRequest,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1)],
    session: Annotated[AsyncSession, Depends(get_session)],
    actor: Annotated[CurrentActor, Depends(get_current_actor)],
    trace_id: Annotated[str, Depends(get_trace_id)],
):
    try:
        return await create_experiment(
            session=session,
            actor=actor,
            body=body,
            idempotency_key=idempotency_key,
            trace_id=trace_id,
        )
    except IdempotencyConflictError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except ForbiddenError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e


# ---------------------------------------------------------------------------
# GET /experiments/{experiment_id}
# ---------------------------------------------------------------------------


@router.get("/experiments/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment_endpoint(
    experiment_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
    actor: Annotated[CurrentActor, Depends(get_current_actor)],
):
    eid = _validate_uuid(experiment_id, "experiment_id")
    try:
        return await get_experiment(session=session, experiment_id=eid, actor=actor)
    except ExperimentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except ForbiddenError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e


# ---------------------------------------------------------------------------
# POST /experiments/{experiment_id}/stroke-events
# ---------------------------------------------------------------------------


@router.post(
    "/experiments/{experiment_id}/stroke-events",
    status_code=202,
    response_model=StrokeEventsResponse,
)
async def append_stroke_events_endpoint(
    experiment_id: str,
    body: StrokeEventsRequest,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1)],
    session: Annotated[AsyncSession, Depends(get_session)],
    actor: Annotated[CurrentActor, Depends(get_current_actor)],
    trace_id: Annotated[str, Depends(get_trace_id)],
):
    eid = _validate_uuid(experiment_id, "experiment_id")

    try:
        return await append_stroke_events(
            session=session,
            actor=actor,
            experiment_id=eid,
            body=body,
            idempotency_key=idempotency_key,
            trace_id=trace_id,
        )
    except ExperimentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except ForbiddenError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except SequenceConflictError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except IdempotencyConflictError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


# ---------------------------------------------------------------------------
# POST /experiments/{experiment_id}/assets
# ---------------------------------------------------------------------------


@router.post(
    "/experiments/{experiment_id}/assets",
    status_code=201,
    response_model=AssetUploadResponse,
)
async def upload_asset_endpoint(
    experiment_id: str,
    file: Annotated[UploadFile, File()],
    asset_type: Annotated[str, Form()],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1)],
    session: Annotated[AsyncSession, Depends(get_session)],
    actor: Annotated[CurrentActor, Depends(get_current_actor)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    trace_id: Annotated[str, Depends(get_trace_id)],
):
    eid = _validate_uuid(experiment_id, "experiment_id")

    # Validate asset_type
    valid_types = {"original_pdf", "page_image", "sketch", "instrument_data", "other"}
    if asset_type not in valid_types:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid asset_type: {asset_type}. Must be one of {valid_types}",
        )

    file_data = await file.read()
    if not file_data:
        raise HTTPException(status_code=422, detail="Empty file")

    content_type = file.content_type
    filename = file.filename or "unnamed"

    try:
        return await upload_asset(
            session=session,
            storage=storage,
            actor=actor,
            experiment_id=eid,
            file_data=file_data,
            filename=filename,
            asset_type=asset_type,
            mime_type=content_type,
            idempotency_key=idempotency_key,
            trace_id=trace_id,
        )
    except ExperimentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except ForbiddenError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except AssetOverwriteError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except IdempotencyConflictError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except OrphanedObjectError as e:
        raise HTTPException(
            status_code=500,
            detail="Asset upload failed and requires storage reconciliation",
        ) from e
