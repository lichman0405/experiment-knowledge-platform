"""Contract tests: JSON Schema validation of sample data.

Validates that every example file conforms to its JSON Schema definition.

References:
  - tests/contract/README.md
  - schemas/*.schema.json
"""

from copy import deepcopy

import jsonschema
import pytest

# ---------------------------------------------------------------------------
# Positive tests — sample data passes its schema
# ---------------------------------------------------------------------------


def test_sample_experiment_passes_schema(experiment_schema, sample_experiment):
    jsonschema.validate(sample_experiment, experiment_schema)


def test_sample_agent_suggestion_passes_schema(agent_suggestion_schema, sample_agent_suggestion):
    jsonschema.validate(sample_agent_suggestion, agent_suggestion_schema)


def test_sample_realtime_event_passes_schema(realtime_event_schema, sample_realtime_event):
    jsonschema.validate(sample_realtime_event, realtime_event_schema)


def test_sample_manifest_passes_schema(enx_manifest_schema, sample_manifest):
    jsonschema.validate(sample_manifest, enx_manifest_schema)


# ---------------------------------------------------------------------------
# Negative tests — bad data is rejected
# ---------------------------------------------------------------------------


def test_experiment_missing_required_fields_fails(experiment_schema, sample_experiment):
    data = deepcopy(sample_experiment)
    del data["title"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, experiment_schema)


def test_experiment_invalid_type_fails(experiment_schema, sample_experiment):
    data = deepcopy(sample_experiment)
    data["experiment_type"] = "invalid_type"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, experiment_schema)


def test_experiment_fields_preserve_confidence_range(experiment_schema, sample_experiment):
    """Confidence values must be 0-1."""
    data = deepcopy(sample_experiment)
    data["fields"]["reaction_temperature"]["confidence"] = 1.5
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, experiment_schema)


def test_agent_suggestion_missing_evidence_fails(agent_suggestion_schema, sample_agent_suggestion):
    data = deepcopy(sample_agent_suggestion)
    del data["evidence"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, agent_suggestion_schema)


def test_agent_suggestion_invalid_level_fails(agent_suggestion_schema, sample_agent_suggestion):
    data = deepcopy(sample_agent_suggestion)
    data["level"] = "B1"  # not a valid level
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, agent_suggestion_schema)


def test_realtime_event_missing_payload_fails(realtime_event_schema, sample_realtime_event):
    data = deepcopy(sample_realtime_event)
    del data["payload"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, realtime_event_schema)


def test_realtime_event_invalid_event_type_fails(realtime_event_schema, sample_realtime_event):
    data = deepcopy(sample_realtime_event)
    data["event_type"] = "unknown_event"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, realtime_event_schema)


def test_enx_manifest_empty_files_fails(enx_manifest_schema, sample_manifest):
    data = deepcopy(sample_manifest)
    data["files"] = []
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, enx_manifest_schema)


def test_enx_manifest_missing_sha256_fails(enx_manifest_schema, sample_manifest):
    data = deepcopy(sample_manifest)
    del data["files"][0]["sha256"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, enx_manifest_schema)


# ---------------------------------------------------------------------------
# Provenance event schema tests
# ---------------------------------------------------------------------------


def test_provenance_event_validates(provenance_event_schema):
    event = {
        "event_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "event_type": "experiment.created",
        "occurred_at": "2026-07-21T00:00:00Z",
        "actor": {"actor_type": "user", "actor_id": "user-1"},
        "object_ref": {"object_type": "experiment", "object_id": "exp-1", "version": 1},
    }
    jsonschema.validate(event, provenance_event_schema)


def test_provenance_event_optional_trace_id(provenance_event_schema):
    event = {
        "event_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "event_type": "experiment.updated",
        "occurred_at": "2026-07-21T00:00:00Z",
        "actor": {"actor_type": "service", "actor_id": "worker-1"},
        "object_ref": {"object_type": "experiment", "object_id": "exp-1"},
        "trace_id": "trace-abc-123",
    }
    jsonschema.validate(event, provenance_event_schema)


# ---------------------------------------------------------------------------
# Duplicate event_id — structural validation only
# (idempotency at the business layer; schema layer ensures uniqueness
#  of event_id format but not cross-event dedup)
# ---------------------------------------------------------------------------


def test_duplicate_event_ids_still_valid_schema(realtime_event_schema, sample_realtime_event):
    """Two events with the same event_id both pass the schema.

    Idempotency is enforced at the business/API layer, not the schema.
    """
    event_a = deepcopy(sample_realtime_event)
    event_b = deepcopy(sample_realtime_event)
    event_b["sequence_no"] = 43  # different sequence, same event_id

    jsonschema.validate(event_a, realtime_event_schema)
    jsonschema.validate(event_b, realtime_event_schema)
