"""Unit tests: unified error response structure and trace_id."""

import uuid
from unittest.mock import Mock

from fastapi.testclient import TestClient

from ekp.api.app import create_app
from ekp.api.deps import CurrentActor, get_current_actor
from ekp.api.errors import ErrorResponse, generate_trace_id
from ekp.infrastructure.database.engine import get_session


class _NoopSession:
    """Minimal session mock for testing error responses without a DB."""

    def __init__(self):
        self._execute_results: list = []

    def begin(self):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args) -> None:
        pass

    async def execute(self, *args, **kwargs):
        if self._execute_results:
            return self._execute_results.pop(0)
        result = Mock()
        result.scalar_one_or_none = Mock(return_value=None)
        result.scalars = Mock(return_value=Mock(all=Mock(return_value=[])))
        return result

    async def get(self, *args, **kwargs):
        return None

    async def flush(self):
        pass

    def add(self, *args):
        pass


async def _noop_session_override():
    """FastAPI-compatible async generator override for get_session."""
    session = _NoopSession()
    async with session as s:
        yield s


def _session_factory(session: _NoopSession):
    """Create a session override that always yields the same pre-configured session."""

    async def override():
        async with session as s:
            yield s

    return override


def _setup_app_with_actor(actor_id: str = "test-user") -> TestClient:
    """Create a TestClient with auth and DB overrides."""
    app = create_app()
    actor = CurrentActor(actor_id=actor_id, roles={"user"})
    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[get_session] = _noop_session_override
    return TestClient(app)


def test_generate_trace_id_is_unpredictable() -> None:
    """Each call to generate_trace_id produces a distinct value."""
    ids = {generate_trace_id() for _ in range(100)}
    assert len(ids) == 100


def test_generate_trace_id_is_32_hex_chars() -> None:
    """Trace IDs are 32-character hex strings (UUID hex)."""
    tid = generate_trace_id()
    assert len(tid) == 32
    assert all(c in "0123456789abcdef" for c in tid)


def test_error_response_serialization() -> None:
    """ErrorResponse serializes to the expected JSON structure."""
    trace_id = generate_trace_id()
    err = ErrorResponse(
        code="NOT_FOUND",
        message="Experiment not found",
        details=None,
        trace_id=trace_id,
    )
    data = err.model_dump(mode="json")
    assert data["code"] == "NOT_FOUND"
    assert data["message"] == "Experiment not found"
    assert data["details"] is None
    assert data["trace_id"] == trace_id


def test_error_response_with_details() -> None:
    """ErrorResponse can carry structured validation details."""
    trace_id = generate_trace_id()
    err = ErrorResponse(
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=[{"loc": ["body", "title"], "msg": "field required", "type": "missing"}],
        trace_id=trace_id,
    )
    data = err.model_dump(mode="json")
    assert len(data["details"]) == 1
    assert data["details"][0]["loc"] == ["body", "title"]


def test_health_endpoint_has_x_trace_id() -> None:
    """Every response includes X-Trace-Id header."""
    client = TestClient(create_app())
    response = client.get("/health")
    assert "X-Trace-Id" in response.headers
    tid = response.headers["X-Trace-Id"]
    assert len(tid) == 32
    assert all(c in "0123456789abcdef" for c in tid)


def test_http_401_error_has_unified_format() -> None:
    """401 responses use the unified {code, message, details, trace_id} format."""
    client = TestClient(create_app())
    response = client.get("/api/v1/experiments/00000000-0000-0000-0000-000000000001")
    assert response.status_code == 401
    body = response.json()
    assert body["code"] == "UNAUTHORIZED"
    assert "message" in body
    assert "trace_id" in body
    # trace_id in body must match X-Trace-Id header
    assert body["trace_id"] == response.headers["X-Trace-Id"]


def test_http_404_error_has_unified_format() -> None:
    """404 responses use the unified error format."""
    client = _setup_app_with_actor()
    response = client.get(f"/api/v1/experiments/{uuid.uuid4()}")
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "NOT_FOUND"
    assert "trace_id" in body
    assert body["trace_id"] == response.headers["X-Trace-Id"]


def test_http_422_error_has_unified_format() -> None:
    """422 validation errors use the unified format with details."""
    client = _setup_app_with_actor()
    response = client.post(
        "/api/v1/experiments",
        headers={"Idempotency-Key": "test-key-422"},
        json={"title": "", "experiment_type": "invalid"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert "details" in body
    assert "trace_id" in body
    assert body["trace_id"] == response.headers["X-Trace-Id"]


def test_http_409_error_has_unified_format() -> None:
    """409 conflict errors use the unified format.

    Simulate an idempotency conflict by pre-configuring the session mock
    to return an existing record with a different hash on the second call.
    """
    import hashlib
    import json

    app = create_app()
    actor = CurrentActor(actor_id="test-user", roles={"user"})
    app.dependency_overrides[get_current_actor] = lambda: actor

    session = _NoopSession()
    # Prepare: _reserve_idempotency first does INSERT ON CONFLICT (rowcount=0
    # means slot taken), then SELECT to fetch existing record.
    # We want the SELECT to return a record with a different hash → 409 conflict.
    existing_record = Mock()
    first_body = {
        "title": "Conflict Test",
        "experiment_type": "material_synthesis",
        "project_id": None,
    }
    first_hash = hashlib.sha256(json.dumps(first_body, sort_keys=True).encode()).hexdigest()
    existing_record.request_hash = first_hash

    # INSERT … ON CONFLICT DO NOTHING RETURNING result
    # .first() returns None → no row inserted → slot was already taken (conflict)
    insert_result = Mock()
    insert_result.first = Mock(return_value=None)

    # SELECT result — returns the existing record with different hash
    conflict_select = Mock()
    conflict_select.scalar_one = Mock(return_value=existing_record)

    session._execute_results = [insert_result, conflict_select]

    app.dependency_overrides[get_session] = _session_factory(session)
    client = TestClient(app)

    response = client.post(
        "/api/v1/experiments",
        headers={"Idempotency-Key": "test-409-key"},
        json={"title": "Different", "experiment_type": "adsorption"},
    )
    assert response.status_code == 409
    body = response.json()
    assert body["code"] == "CONFLICT"
    assert "trace_id" in body
    assert body["trace_id"] == response.headers["X-Trace-Id"]


def test_x_trace_id_consistent_across_errors() -> None:
    """Every error response has X-Trace-Id, and it matches the body trace_id."""
    client = TestClient(create_app())
    responses = [
        client.get("/api/v1/experiments/00000000-0000-0000-0000-000000000001"),  # 401
        client.post("/api/v1/experiments", json={"title": "X"}, headers={}),  # 422 (no idem key)
    ]
    for resp in responses:
        assert "X-Trace-Id" in resp.headers, f"Missing X-Trace-Id for {resp.status_code}"
        body = resp.json()
        assert "trace_id" in body, f"Missing trace_id in body for {resp.status_code}"
        assert body["trace_id"] == resp.headers["X-Trace-Id"], (
            f"trace_id mismatch: body={body['trace_id']} header={resp.headers['X-Trace-Id']}"
        )


def test_unhandled_exception_returns_unified_500_json() -> None:
    """Unhandled RuntimeError returns unified 500 JSON with X-Trace-Id header.

    Uses ``raise_server_exceptions=False`` so the TestClient receives the
    actual HTTP 500 response produced by the global exception handler rather
    than propagating the exception directly.
    """
    app = create_app()

    @app.get("/__raise_runtime_error__")
    async def _raise():
        raise RuntimeError("simulated internal failure")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/__raise_runtime_error__")

    assert response.status_code == 500
    body = response.json()
    assert body["code"] == "INTERNAL_ERROR"
    assert body["message"] == "Internal server error"
    assert body["details"] is None
    assert "trace_id" in body
    assert body["trace_id"] == response.headers["X-Trace-Id"]

    # Must NOT leak exception text
    assert "simulated" not in body["message"]
    assert "RuntimeError" not in body["message"]
    assert "Traceback" not in str(body)
