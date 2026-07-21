"""Shared fixtures for contract tests."""

import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from ekp.api.app import create_app

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS_DIR = ROOT / "schemas"
EXAMPLES_DIR = ROOT / "examples"
DOCS_DIR = ROOT / "docs"


def _load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# Schema fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def experiment_schema() -> dict:
    return _load_json(SCHEMAS_DIR / "experiment.schema.json")


@pytest.fixture(scope="session")
def agent_suggestion_schema() -> dict:
    return _load_json(SCHEMAS_DIR / "agent-suggestion.schema.json")


@pytest.fixture(scope="session")
def realtime_event_schema() -> dict:
    return _load_json(SCHEMAS_DIR / "realtime-event.schema.json")


@pytest.fixture(scope="session")
def enx_manifest_schema() -> dict:
    return _load_json(SCHEMAS_DIR / "enx-manifest.schema.json")


@pytest.fixture(scope="session")
def provenance_event_schema() -> dict:
    return _load_json(SCHEMAS_DIR / "provenance-event.schema.json")


# ---------------------------------------------------------------------------
# Example fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def sample_experiment() -> dict:
    return _load_json(EXAMPLES_DIR / "sample-experiment.json")


@pytest.fixture(scope="session")
def sample_agent_suggestion() -> dict:
    return _load_json(EXAMPLES_DIR / "sample-agent-suggestion.json")


@pytest.fixture(scope="session")
def sample_realtime_event() -> dict:
    return _load_json(EXAMPLES_DIR / "sample-realtime-event.json")


@pytest.fixture(scope="session")
def sample_manifest() -> dict:
    return _load_json(EXAMPLES_DIR / "sample-manifest.json")


# ---------------------------------------------------------------------------
# OpenAPI fixture
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def openapi_spec() -> dict:
    return _load_yaml(DOCS_DIR / "04-api" / "openapi.yaml")


# ---------------------------------------------------------------------------
# FastAPI TestClient
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def client() -> TestClient:
    app = create_app()
    return TestClient(app)
