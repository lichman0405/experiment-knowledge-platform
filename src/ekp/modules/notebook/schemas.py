"""Pydantic schemas for the Notebook API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RequestModel(BaseModel):
    """Base for client-controlled payloads; identity fields may not be ignored."""

    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Create Experiment
# ---------------------------------------------------------------------------


class CreateExperimentRequest(RequestModel):
    title: str = Field(..., min_length=1, max_length=512)
    experiment_type: str = Field(..., pattern=r"^(material_synthesis|adsorption|sensor_test)$")
    project_id: str | None = None


class AssetSummary(BaseModel):
    asset_id: UUID
    asset_type: str
    object_key: str
    sha256: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    size_bytes: int = Field(..., ge=0)
    mime_type: str | None = None
    created_at: datetime


class ExperimentResponse(BaseModel):
    experiment_id: UUID
    version: int
    title: str
    experiment_type: str
    status: str
    project_id: str | None = None
    created_at: datetime
    updated_at: datetime
    document: dict = Field(default_factory=dict)
    assets: list[AssetSummary] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Stroke Events
# ---------------------------------------------------------------------------


class StrokeEventDTO(RequestModel):
    """Client-submitted stroke event. experiment_id comes from URL path, session_id from request."""

    event_id: UUID
    sequence_no: int = Field(..., ge=0)
    page_id: str | None = None
    event_type: str = Field(
        ...,
        pattern=r"^(stroke_begin|stroke_points|stroke_end|erase|page_snapshot)$",
    )
    occurred_at: datetime
    payload: dict


class StrokeEventsRequest(RequestModel):
    """Batch of stroke events for a session."""

    session_id: UUID
    events: list[StrokeEventDTO] = Field(..., min_length=1)


class StrokeEventsResponse(BaseModel):
    accepted: int
    duplicate: int
    rejected: int
    details: list[dict] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Asset Upload
# ---------------------------------------------------------------------------


class AssetUploadResponse(BaseModel):
    asset_id: UUID
    experiment_id: UUID
    asset_type: str
    object_key: str
    sha256: str
    size_bytes: int
    mime_type: str | None = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------


class ErrorResponse(BaseModel):
    detail: str
    error_type: str = "validation_error"
