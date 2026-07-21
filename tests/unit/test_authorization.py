"""Unit tests for authentication and project authorization primitives."""

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from ekp.api.app import create_app
from ekp.api.deps import CurrentActor, get_current_actor
from ekp.modules.notebook.schemas import CreateExperimentRequest


def test_project_member_can_access_declared_project() -> None:
    actor = CurrentActor(
        actor_id="member-1",
        roles={"user"},
        project_ids={"project-a"},
    )

    assert actor.can_access_project("project-a") is True
    assert actor.can_access_project("project-b") is False


@pytest.mark.parametrize("role", ["admin", "service"])
def test_privileged_actor_can_access_any_project(role: str) -> None:
    actor = CurrentActor(actor_id=f"{role}-1", roles={role})

    assert actor.can_access_project("project-a") is True


def test_personal_experiment_creation_does_not_require_project_membership() -> None:
    actor = CurrentActor(actor_id="user-1", roles={"user"})

    assert actor.can_access_project(None) is True


def test_default_actor_dependency_denies_unauthenticated_requests() -> None:
    with pytest.raises(HTTPException) as exc_info:
        get_current_actor()

    assert exc_info.value.status_code == 401


def test_client_cannot_supply_created_by() -> None:
    with pytest.raises(ValidationError):
        CreateExperimentRequest.model_validate(
            {
                "title": "Spoofed Actor",
                "experiment_type": "material_synthesis",
                "created_by": "admin",
            }
        )


def test_notebook_endpoint_denies_request_without_actor() -> None:
    from fastapi.testclient import TestClient

    response = TestClient(create_app()).get(
        "/api/v1/experiments/00000000-0000-0000-0000-000000000001"
    )

    assert response.status_code == 401
