"""Public data models for normalized evidence results and feedback."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum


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


class FeedbackLabel(StrEnum):
    """A relevance judgment for an evidence result."""

    RELEVANT = "relevant"
    IRRELEVANT = "irrelevant"


@dataclass(frozen=True, slots=True)
class RelevanceFeedback:
    """User feedback for one evidence result."""

    url: str
    label: FeedbackLabel


@dataclass(frozen=True, slots=True)
class SearchSession:
    """State needed for a future retrieve, rank, feedback, rerank workflow."""

    query: str
    candidates: tuple[Evidence, ...]
    ranked_results: tuple[Evidence, ...]
    feedback: tuple[RelevanceFeedback, ...] = ()
