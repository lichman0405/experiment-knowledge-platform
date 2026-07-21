"""Static security regressions for Notebook route wiring."""

import ast
import inspect
from pathlib import Path

from ekp.modules.notebook import router as router_module


def test_every_notebook_resource_endpoint_injects_actor() -> None:
    endpoints = [
        router_module.create_experiment_endpoint,
        router_module.get_experiment_endpoint,
        router_module.append_stroke_events_endpoint,
        router_module.upload_asset_endpoint,
    ]

    for endpoint in endpoints:
        signature = inspect.signature(endpoint)
        assert "actor" in signature.parameters, f"{endpoint.__name__} lacks CurrentActor"


def test_router_has_no_consecutive_unreachable_return() -> None:
    source = Path(router_module.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)

    for function in (node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef)):
        for previous, current in zip(function.body, function.body[1:], strict=False):
            assert not isinstance(previous, ast.Return), (
                f"{function.name} has unreachable code after return on line "
                f"{previous.lineno}: next statement line {current.lineno}"
            )
