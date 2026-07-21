"""Knowledge repository — vector search abstraction.

pgvector is the first-stage backend, isolated behind this interface
so it can be swapped without changing business modules.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SearchHit:
    """A single search result with citation metadata."""

    source_id: str
    source_type: str  # literature, sop, experiment, equipment_rule, validated_experience
    title: str
    locator: str
    excerpt: str | None = None
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchRequest:
    """A vector search request."""

    query_text: str
    top_k: int = 5
    source_types: list[str] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class VectorRepository(ABC):
    """Low-level vector store operations.

    Prefer KnowledgeRepository for business-layer retrieval.
    """

    @abstractmethod
    async def search(self, embedding: list[float], top_k: int = 5) -> list[SearchHit]:
        """Search by embedding vector."""
        ...

    @abstractmethod
    async def upsert(
        self, source_id: str, embedding: list[float], metadata: dict[str, Any]
    ) -> None:
        """Insert or update a vector entry."""
        ...

    @abstractmethod
    async def delete(self, source_id: str) -> None:
        """Remove a vector entry."""
        ...


class KnowledgeRepository(ABC):
    """High-level knowledge retrieval interface.

    Handles search → embedding → vector retrieval → result assembly.
    Business modules use this, not VectorRepository directly.
    """

    @abstractmethod
    async def search(self, request: SearchRequest) -> list[SearchHit]:
        """Search the knowledge base and return ranked, citable results."""
        ...

    @abstractmethod
    async def index(
        self, source_id: str, source_type: str, text: str, metadata: dict[str, Any]
    ) -> None:
        """Index a new document or update an existing one."""
        ...

    @abstractmethod
    async def health(self) -> bool:
        """Check whether the knowledge store is reachable."""
        ...
