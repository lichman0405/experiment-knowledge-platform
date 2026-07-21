"""Contract tests: OpenAPI specification.

Validates that the OpenAPI document is well-formed, internally consistent,
and follows the REST layering rules.
"""


def test_openapi_spec_loads(openapi_spec):
    """The OpenAPI YAML file must parse to a dict."""
    assert isinstance(openapi_spec, dict)
    assert "openapi" in openapi_spec


def test_openapi_version_is_3_1(openapi_spec):
    assert openapi_spec["openapi"] == "3.1.0"


def test_openapi_info_version_is_0_2(openapi_spec):
    assert openapi_spec["info"]["version"] == "0.2.0"


def test_openapi_has_info(openapi_spec):
    info = openapi_spec.get("info", {})
    assert "title" in info
    assert "version" in info


def test_openapi_has_paths(openapi_spec):
    paths = openapi_spec.get("paths", {})
    assert isinstance(paths, dict)
    assert len(paths) > 0


def test_openapi_has_health_and_ready(openapi_spec):
    assert "/health" in openapi_spec["paths"]
    assert "/ready" in openapi_spec["paths"]


def test_openapi_has_experiments_endpoint(openapi_spec):
    assert "/experiments" in openapi_spec["paths"]


def test_openapi_has_experiment_get_endpoint(openapi_spec):
    assert "/experiments/{experiment_id}" in openapi_spec["paths"]


def test_openapi_has_stroke_events_endpoint(openapi_spec):
    assert "/experiments/{experiment_id}/stroke-events" in openapi_spec["paths"]


def test_openapi_has_assets_endpoint(openapi_spec):
    assert "/experiments/{experiment_id}/assets" in openapi_spec["paths"]


def test_openapi_has_suggestions_endpoint(openapi_spec):
    assert "/experiments/{experiment_id}/suggestions" in openapi_spec["paths"]


def test_openapi_has_exports_endpoint(openapi_spec):
    assert "/experiments/{experiment_id}/exports" in openapi_spec["paths"]


def test_openapi_has_reviews_endpoint(openapi_spec):
    assert "/experiments/{experiment_id}/reviews" in openapi_spec["paths"]


def test_openapi_paths_have_operation_ids(openapi_spec):
    for path, methods in openapi_spec["paths"].items():
        for method, operation in methods.items():
            if method in ("parameters", "servers", "summary", "description"):
                continue
            assert "operationId" in operation, f"{method.upper()} {path} is missing operationId"


def test_openapi_create_experiment_requires_idempotency_key(openapi_spec):
    post_op = openapi_spec["paths"]["/experiments"]["post"]
    params = post_op.get("parameters", [])
    idem_key = [p for p in params if p.get("name") == "Idempotency-Key"]
    assert len(idem_key) == 1
    assert idem_key[0]["required"] is True


def test_create_experiment_request_cannot_spoof_actor(openapi_spec):
    request_schema = openapi_spec["paths"]["/experiments"]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    properties = request_schema.get("properties", {})

    assert "created_by" not in properties
    assert request_schema.get("additionalProperties") is False


def test_openapi_stroke_events_requires_idempotency_key(openapi_spec):
    post_op = openapi_spec["paths"]["/experiments/{experiment_id}/stroke-events"]["post"]
    params = post_op.get("parameters", [])
    idem_key = [p for p in params if p.get("name") == "Idempotency-Key"]
    assert len(idem_key) == 1
    assert idem_key[0]["required"] is True


def test_openapi_components_section_exists(openapi_spec):
    components = openapi_spec.get("components", {})
    assert "schemas" in components
    assert "parameters" in components


# ---------------------------------------------------------------------------
# StrokeEvent REST layering tests
# ---------------------------------------------------------------------------


def test_stroke_event_dto_excludes_experiment_id(openapi_spec):
    """StrokeEventDTO must NOT include experiment_id — it comes from the URL path."""
    dto = openapi_spec["components"]["schemas"]["StrokeEventDTO"]
    assert "experiment_id" not in dto.get("properties", {})
    assert "session_id" not in dto.get("properties", {})


def test_stroke_events_request_includes_session_id(openapi_spec):
    """The wrapping StrokeEventsRequest must include session_id."""
    req = openapi_spec["components"]["schemas"]["StrokeEventsRequest"]
    assert "session_id" in req.get("required", [])


def test_stroke_events_request_includes_events_array(openapi_spec):
    req = openapi_spec["components"]["schemas"]["StrokeEventsRequest"]
    assert "events" in req.get("required", [])


def test_canonical_event_includes_experiment_id_and_session_id(openapi_spec):
    """StrokeEventCanonical must include both experiment_id and session_id."""
    canonical = openapi_spec["components"]["schemas"]["StrokeEventCanonical"]
    # The canonical event merges the DTO with required experiment_id and session_id
    assert "experiment_id" in canonical["allOf"][1]["required"]
    assert "session_id" in canonical["allOf"][1]["required"]


# ---------------------------------------------------------------------------
# Review endpoint — no reviewer_id in request body
# ---------------------------------------------------------------------------


def test_openapi_review_request_excludes_reviewer_id(openapi_spec):
    """Review request body must NOT include reviewer_id — server sets it from CurrentActor."""
    review_body = (
        openapi_spec["paths"]["/experiments/{experiment_id}/reviews"]["post"]
        .get("requestBody", {})
        .get("content", {})
        .get("application/json", {})
        .get("schema", {})
    )
    properties = review_body.get("properties", {})
    assert "reviewer_id" not in properties
    assert "experiment_version" in review_body.get("required", [])
    assert "decision" in review_body.get("required", [])


# ---------------------------------------------------------------------------
# Asset endpoint Idempotency-Key
# ---------------------------------------------------------------------------


def test_openapi_asset_upload_requires_idempotency_key(openapi_spec):
    """POST /experiments/{experiment_id}/assets must require Idempotency-Key."""
    post_op = openapi_spec["paths"]["/experiments/{experiment_id}/assets"]["post"]
    params = post_op.get("parameters", [])
    idem_key = [p for p in params if p.get("name") == "Idempotency-Key"]
    assert len(idem_key) == 1
    assert idem_key[0]["required"] is True


# ---------------------------------------------------------------------------
# Every write operation must declare required Idempotency-Key
# ---------------------------------------------------------------------------


_WRITE_METHODS = {"post", "put", "patch", "delete"}


def test_every_write_operation_requires_idempotency_key(openapi_spec):
    """Every POST/PUT/PATCH/DELETE operation in the OpenAPI spec must declare
    a required Idempotency-Key header parameter.

    Phase 1B endpoints that are declared but not yet implemented are still
    checked — only the contract is enforced here, not the implementation.
    """
    violations: list[str] = []
    for path, methods in openapi_spec["paths"].items():
        for method, operation in methods.items():
            if method not in _WRITE_METHODS:
                continue
            params = operation.get("parameters", [])
            idem_params = [p for p in params if p.get("name") == "Idempotency-Key"]
            if not idem_params:
                violations.append(f"{method.upper()} {path}: missing Idempotency-Key")
            elif not idem_params[0].get("required", False):
                violations.append(f"{method.upper()} {path}: Idempotency-Key is not required")

    assert not violations, (
        "The following write operations in OpenAPI are missing a required "
        "Idempotency-Key header:\n" + "\n".join(violations)
    )


# ---------------------------------------------------------------------------
# Unified error response schema
# ---------------------------------------------------------------------------


def test_openapi_has_error_response_schema(openapi_spec):
    """The OpenAPI spec must define an ErrorResponse schema."""
    schemas = openapi_spec["components"]["schemas"]
    assert "ErrorResponse" in schemas
    error_schema = schemas["ErrorResponse"]
    assert "code" in error_schema["required"]
    assert "message" in error_schema["required"]
    assert "trace_id" in error_schema["required"]
    assert "code" in error_schema["properties"]
    assert "trace_id" in error_schema["properties"]


# ---------------------------------------------------------------------------
# ErrorResponse references in 4xx/5xx responses
# ---------------------------------------------------------------------------


def test_all_4xx_5xx_responses_reference_error_response(openapi_spec):
    """Every 4xx or 5xx response in an implemented operation must reference
    ``#/components/schemas/ErrorResponse`` so clients can parse errors
    uniformly.

    Stub endpoints (no requestBody, no implemented router) at phase 1A are
    excluded — they declare response schemas but have no backing handler yet.
    """
    # Stubs in Phase 1A: suggestions, exports, reviews — no handler yet
    _stub_paths = {
        "/experiments/{experiment_id}/suggestions",
        "/experiments/{experiment_id}/exports",
        "/experiments/{experiment_id}/reviews",
    }

    violations: list[str] = []
    for path, methods in openapi_spec["paths"].items():
        if path in _stub_paths:
            continue
        for method, operation in methods.items():
            if not isinstance(operation, dict):
                continue
            responses = operation.get("responses", {})
            for status in responses:
                if not status.startswith("4") and not status.startswith("5"):
                    continue
                resp = responses[status]
                content_ref = (
                    resp.get("content", {})
                    .get("application/json", {})
                    .get("schema", {})
                    .get("$ref")
                )
                if content_ref != "#/components/schemas/ErrorResponse":
                    violations.append(
                        f"{method.upper()} {path} {status}: "
                        f"missing $ref to ErrorResponse (got {content_ref!r})"
                    )

    assert not violations, (
        "The following 4xx/5xx responses must reference "
        "#/components/schemas/ErrorResponse:\n" + "\n".join(violations)
    )


# ---------------------------------------------------------------------------
# Idempotency-Key must reject empty strings (min_length=1 on router header)
# ---------------------------------------------------------------------------


def test_empty_idempotency_key_rejected_with_422() -> None:
    """Empty Idempotency-Key header → 422 validation error."""
    from fastapi.testclient import TestClient

    from ekp.api.app import create_app
    from ekp.api.deps import CurrentActor, get_current_actor
    from ekp.infrastructure.database.engine import get_session

    app = create_app()
    actor = CurrentActor(actor_id="test-user", roles={"user"})

    async def _noop_session():
        class _S:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *a):
                pass

            async def execute(self, *a, **kw):
                from unittest.mock import Mock

                m = Mock()
                m.rowcount = 1
                return m

            async def get(self, *a, **kw):
                return None

            async def flush(self):
                pass

            def add(self, *a):
                pass

        async with _S() as s:
            yield s

    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[get_session] = _noop_session
    client = TestClient(app)

    resp = client.post(
        "/api/v1/experiments",
        headers={"Idempotency-Key": ""},
        json={"title": "Test", "experiment_type": "material_synthesis"},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["trace_id"] == resp.headers["X-Trace-Id"]
