"""OcrAdapter — unified OCR interface.

Business modules MUST depend on this protocol, never on vendor OCR SDKs directly.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class OcrRequest:
    """A request to perform OCR on a document region."""

    asset_path: str
    page: int | None = None
    bbox: list[float] | None = None  # [x1, y1, x2, y2]
    languages: list[str] = field(default_factory=lambda: ["zh", "en"])
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class OcrResult:
    """The result of an OCR operation."""

    text: str
    confidence: float
    bbox: list[float] | None = None
    raw_response: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class OcrAdapter(ABC):
    """Protocol for all OCR operations.

    Handles handwriting recognition, formula detection, and sketch parsing
    through a single interface. Start with a mock; later swap for real OCR.
    """

    @abstractmethod
    async def recognize(self, request: OcrRequest) -> OcrResult:
        """Run OCR on the requested region and return structured results."""
        ...

    @abstractmethod
    async def health(self) -> bool:
        """Check whether the OCR service is reachable."""
        ...
