"""Package-specific exceptions."""

from __future__ import annotations


class EvidenceFetcherError(Exception):
    """Base class for evidence-fetcher errors."""


class EvidenceConfigurationError(EvidenceFetcherError):
    """Raised when required provider configuration is missing or invalid."""


class EvidenceRequestError(EvidenceFetcherError):
    """Raised when a provider request fails."""


class EvidenceResponseError(EvidenceFetcherError):
    """Raised when a provider response is malformed or unusable."""
