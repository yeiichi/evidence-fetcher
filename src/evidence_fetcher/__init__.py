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
from evidence_fetcher.refinement import QueryRefiner, TfidfQueryRefiner

__version__ = "0.2.0"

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
    "QueryRefiner",
    "SearchSession",
    "TfidfEvidenceRanker",
    "TfidfQueryRefiner",
    "__version__",
    "fetch_evidence",
]
