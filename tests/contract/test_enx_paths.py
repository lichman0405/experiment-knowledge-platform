"""Contract tests: ENX manifest and path-traversal safety.

ENX is the portable experiment package format. Its manifest MUST prevent
path-traversal attacks so that extracting an ENX archive cannot write
outside the intended directory.
"""

import jsonschema
import pytest


def test_enx_path_traversal_rejected(enx_manifest_schema, sample_manifest):
    """A file path containing '../' must fail validation."""
    from copy import deepcopy

    data = deepcopy(sample_manifest)
    data["files"][0]["path"] = "../escape/original.pdf"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, enx_manifest_schema)


def test_enx_absolute_path_rejected(enx_manifest_schema, sample_manifest):
    """A file path starting with '/' must fail validation."""
    from copy import deepcopy

    data = deepcopy(sample_manifest)
    data["files"][0]["path"] = "/etc/passwd"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, enx_manifest_schema)


def test_enx_multiple_dot_dot_slash_rejected(enx_manifest_schema, sample_manifest):
    """Multiple '../' sequences must fail validation."""
    from copy import deepcopy

    data = deepcopy(sample_manifest)
    data["files"][0]["path"] = "a/../../b/../../../etc/shadow"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, enx_manifest_schema)


def test_enx_normal_path_accepted(enx_manifest_schema, sample_manifest):
    """A normal relative path must pass validation."""
    jsonschema.validate(sample_manifest, enx_manifest_schema)


def test_enx_nested_path_accepted(enx_manifest_schema, sample_manifest):
    """A nested but safe path must pass validation."""
    from copy import deepcopy

    data = deepcopy(sample_manifest)
    data["files"][0]["path"] = "original/2026/07/experiment.pdf"
    jsonschema.validate(data, enx_manifest_schema)


def test_enx_sha256_must_be_64_hex(enx_manifest_schema, sample_manifest):
    """SHA256 must be exactly 64 lowercase hex characters."""
    from copy import deepcopy

    data = deepcopy(sample_manifest)
    data["files"][0]["sha256"] = "too-short"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, enx_manifest_schema)


def test_enx_manifest_self_consistency(enx_manifest_schema, sample_manifest):
    """The example manifest's experiment_id matches other examples."""
    assert sample_manifest["experiment_id"] == "3f714b65-bc63-4f3b-b067-f145a3cf86a1"
    assert sample_manifest["enx_version"] == "0.2.0"
    assert len(sample_manifest["files"]) >= 1
