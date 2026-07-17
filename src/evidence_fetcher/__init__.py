"""Top-level package for evidence-fetcher."""

from __future__ import annotations

from evidence_fetcher.api import fetch_evidence
from evidence_fetcher.exceptions import (
    EvidenceConfigurationError,
    EvidenceFetcherError,
    EvidenceRequestError,
    EvidenceResponseError,
)
from evidence_fetcher.models import Evidence

__version__ = "0.1.0"

__all__ = [
    "Evidence",
    "EvidenceConfigurationError",
    "EvidenceFetcherError",
    "EvidenceRequestError",
    "EvidenceResponseError",
    "__version__",
    "fetch_evidence",
]
