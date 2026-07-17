"""Brave Search provider implementation."""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

from evidence_fetcher._http import SearchHttpClient
from evidence_fetcher.exceptions import (
    EvidenceConfigurationError,
    EvidenceResponseError,
)
from evidence_fetcher.models import Evidence

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"
BRAVE_API_KEY_ENV = "BRAVE_SEARCH_API_KEY"


class BraveSearchProvider:
    """Fetch and normalize web results from Brave Search."""

    def __init__(
        self,
        http_client: SearchHttpClient,
        *,
        api_key: str | None = None,
        timeout: float = 10.0,
    ) -> None:
        self._http_client = http_client
        self._api_key = api_key if api_key is not None else os.getenv(BRAVE_API_KEY_ENV)
        self._timeout = timeout

    def search(self, query: str, *, limit: int) -> list[Evidence]:
        if not self._api_key:
            raise EvidenceConfigurationError(
                f"Set {BRAVE_API_KEY_ENV} to use Brave Search"
            )

        response = self._http_client.get_json(
            BRAVE_SEARCH_URL,
            params={
                "q": query,
                "count": limit,
            },
            headers={
                "Accept": "application/json",
                "X-Subscription-Token": self._api_key,
            },
            timeout=self._timeout,
        )
        return _normalize_response(response, limit=limit)


def _normalize_response(response: Mapping[str, Any], *, limit: int) -> list[Evidence]:
    web = response.get("web")
    if web is None:
        return []
    if not isinstance(web, Mapping):
        raise EvidenceResponseError("Brave response field 'web' is not an object")

    raw_results = web.get("results")
    if raw_results is None:
        return []
    if not isinstance(raw_results, list):
        raise EvidenceResponseError("Brave response field 'web.results' is not a list")

    evidence: list[Evidence] = []
    for index, raw_result in enumerate(raw_results[:limit], start=1):
        if not isinstance(raw_result, Mapping):
            raise EvidenceResponseError("Brave result is not an object")

        title = _required_string(raw_result, "title")
        url = _required_string(raw_result, "url")
        snippet = _optional_string(raw_result, "description")

        evidence.append(
            Evidence(
                title=title,
                url=url,
                snippet=snippet,
                source="brave",
                rank=index,
            )
        )

    return evidence


def _required_string(result: Mapping[str, Any], field: str) -> str:
    value = result.get(field)
    if not isinstance(value, str) or not value.strip():
        raise EvidenceResponseError(f"Brave result field '{field}' is missing")
    return value.strip()


def _optional_string(result: Mapping[str, Any], field: str) -> str:
    value = result.get(field)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise EvidenceResponseError(f"Brave result field '{field}' is not a string")
    return value.strip()
