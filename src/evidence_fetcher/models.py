"""Public data models for normalized evidence results."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class Evidence:
    """A normalized search result returned by evidence-fetcher."""

    title: str
    url: str
    snippet: str
    source: str
    rank: int | None = None

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable representation of the evidence."""
        return asdict(self)
