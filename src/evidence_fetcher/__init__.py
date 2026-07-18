"""Top-level package for evidence-fetcher."""

from __future__ import annotations

from evidence_fetcher.api import fetch_evidence
from evidence_fetcher.exceptions import (
    EvidenceConfigurationError,
    EvidenceFetcherError,
    EvidenceRequestError,
    EvidenceResponseError,
)
from evidence_fetcher.models import (
    Evidence,
    FeedbackLabel,
    RelevanceFeedback,
    SearchSession,
)
from evidence_fetcher.ranking import (
    EvidenceRanker,
    FeedbackAwareEvidenceRanker,
    TfidfEvidenceRanker,
)

__version__ = "0.1.0"

__all__ = [
    "Evidence",
    "EvidenceRanker",
    "EvidenceConfigurationError",
    "EvidenceFetcherError",
    "EvidenceRequestError",
    "EvidenceResponseError",
    "FeedbackAwareEvidenceRanker",
    "FeedbackLabel",
    "RelevanceFeedback",
    "SearchSession",
    "TfidfEvidenceRanker",
    "__version__",
    "fetch_evidence",
]
