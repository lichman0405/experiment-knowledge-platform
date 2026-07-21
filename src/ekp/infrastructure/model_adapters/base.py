"""ModelAdapter — unified LLM interface.

Business modules MUST depend on this protocol, never on vendor SDKs directly.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ModelRequest:
    """A request to a language model."""

    messages: list[dict[str, Any]]
    max_tokens: int = 2048
    temperature: float = 0.0
    response_schema: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ModelResponse:
    """A structured response from a language model."""

    content: str
    structured: dict[str, Any] | None = None
    finish_reason: str = "stop"
    model: str = ""
    usage: dict[str, int] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


class ModelAdapter(ABC):
    """Protocol for all model invocations.

    Every model call — suggestion generation, pre-review, extraction,
    summarization — goes through this single interface.
    """

    @abstractmethod
    async def generate(self, request: ModelRequest) -> ModelResponse:
        """Send a request and return a structured response."""
        ...

    @abstractmethod
    async def health(self) -> bool:
        """Check whether the model endpoint is reachable."""
        ...
