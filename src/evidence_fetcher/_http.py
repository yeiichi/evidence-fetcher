"""Mockable HTTP boundary for providers."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from evidence_fetcher.exceptions import EvidenceRequestError, EvidenceResponseError


class SearchHttpClient(Protocol):
    """Minimal HTTP client interface used by search providers."""

    def get_json(
        self,
        url: str,
        *,
        params: Mapping[str, str | int],
        headers: Mapping[str, str],
        timeout: float,
    ) -> Mapping[str, Any]:
        """Return a decoded JSON object from an HTTP GET request."""


class UrlLibSearchHttpClient:
    """Standard-library HTTP client implementation."""

    def get_json(
        self,
        url: str,
        *,
        params: Mapping[str, str | int],
        headers: Mapping[str, str],
        timeout: float,
    ) -> Mapping[str, Any]:
        query = urlencode(params)
        request = Request(
            f"{url}?{query}",
            headers=dict(headers),
            method="GET",
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                body = response.read()
        except HTTPError as exc:
            raise EvidenceRequestError(
                f"Search provider returned HTTP {exc.code}"
            ) from exc
        except URLError as exc:
            raise EvidenceRequestError(
                f"Search provider request failed: {exc}"
            ) from exc
        except OSError as exc:
            raise EvidenceRequestError(
                f"Search provider request failed: {exc}"
            ) from exc

        try:
            decoded = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise EvidenceResponseError(
                "Search provider returned invalid JSON"
            ) from exc

        if not isinstance(decoded, Mapping):
            raise EvidenceResponseError(
                "Search provider returned a non-object response"
            )
        return decoded
