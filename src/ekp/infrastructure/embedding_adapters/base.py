"""EmbeddingAdapter — unified embedding interface.

Business modules MUST depend on this protocol, never on vendor embedding SDKs directly.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class EmbeddingRequest:
    """A request to compute embeddings for one or more texts."""

    texts: list[str]
    model: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class EmbeddingResult:
    """The result of an embedding computation."""

    embeddings: list[list[float]]
    dimensions: int
    model: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class EmbeddingAdapter(ABC):
    """Protocol for all embedding operations.

    Text → vector conversion through a single interface.
    Start with a mock; later swap for real embedding service.
    """

    @abstractmethod
    async def embed(self, request: EmbeddingRequest) -> EmbeddingResult:
        """Compute embeddings for the given texts."""
        ...

    @abstractmethod
    async def health(self) -> bool:
        """Check whether the embedding service is reachable."""
        ...
