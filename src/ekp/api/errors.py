"""Unified error responses, trace ID generation, and exception handlers."""

import logging
import uuid
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def generate_trace_id() -> str:
    """Return an unpredictable server-generated trace identifier."""
    return uuid.uuid4().hex


class ErrorResponse(BaseModel):
    """Unified error body returned for every HTTP error.

    - ``code``: machine-readable error code (e.g. ``NOT_FOUND``, ``VALIDATION_ERROR``)
    - ``message``: human-readable description
    - ``details``: optional list of structured details (field errors, conflict info, etc.)
    - ``trace_id``: server-generated request trace identifier, also returned in ``X-Trace-Id``
    """

    code: str
    message: str
    details: list[dict[str, Any]] | None = Field(default=None)
    trace_id: str

    model_config = {"json_schema_serialization_defaults_required": True}


# Mapping from HTTP status codes to error codes
_STATUS_TO_CODE: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    500: "INTERNAL_ERROR",
}


def _get_trace_id(request: Request) -> str:
    """Extract trace_id from request state. Must be set by TraceIdMiddleware."""
    return getattr(request.state, "trace_id", "unknown")


# ---------------------------------------------------------------------------
# Exception handlers — registered in app.py
# ---------------------------------------------------------------------------


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    """Convert Starlette/FastAPI HTTPException to unified error format."""
    trace_id = _get_trace_id(request)
    status_code = exc.status_code
    body = ErrorResponse(
        code=_STATUS_TO_CODE.get(status_code, "HTTP_ERROR"),
        message=str(exc.detail),
        details=None,
        trace_id=trace_id,
    )
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(mode="json"),
        headers={"X-Trace-Id": trace_id},
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Convert Pydantic validation errors (422) to unified error format."""
    trace_id = _get_trace_id(request)
    details: list[dict[str, Any]] = []
    for error in exc.errors():
        details.append(
            {
                "loc": list(error["loc"]),
                "msg": error["msg"],
                "type": error["type"],
            }
        )
    body = ErrorResponse(
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=details,
        trace_id=trace_id,
    )
    return JSONResponse(
        status_code=422,
        content=body.model_dump(mode="json"),
        headers={"X-Trace-Id": trace_id},
    )


async def generic_exception_handler(
    request: Request,
    _exc: Exception,
) -> JSONResponse:
    """Convert any unhandled exception to a safe, unified 500 error.

    - Never leaks exception text or stack traces to the client.
    - Logs the real exception with the trace_id for server-side forensics.
    - Always includes the same X-Trace-Id header as the body field.
    """
    trace_id = _get_trace_id(request)
    logger.exception(
        "Unhandled exception during request processing",
        extra={"trace_id": trace_id},
    )
    body = ErrorResponse(
        code="INTERNAL_ERROR",
        message="Internal server error",
        details=None,
        trace_id=trace_id,
    )
    return JSONResponse(
        status_code=500,
        content=body.model_dump(mode="json"),
        headers={"X-Trace-Id": trace_id},
    )
