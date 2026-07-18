from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import pytest

from evidence_fetcher import Evidence, fetch_evidence
from evidence_fetcher.exceptions import (
    EvidenceConfigurationError,
    EvidenceRequestError,
    EvidenceResponseError,
)


class FakeHttpClient:
    def __init__(self, response: Mapping[str, Any] | None = None) -> None:
        self.response = response if response is not None else {"web": {"results": []}}
        self.requests: list[dict[str, object]] = []

    def get_json(
        self,
        url: str,
        *,
        params: Mapping[str, str | int],
        headers: Mapping[str, str],
        timeout: float,
    ) -> Mapping[str, Any]:
        self.requests.append(
            {
                "url": url,
                "params": params,
                "headers": headers,
                "timeout": timeout,
            }
        )
        return self.response


class FailingHttpClient:
    def get_json(
        self,
        url: str,
        *,
        params: Mapping[str, str | int],
        headers: Mapping[str, str],
        timeout: float,
    ) -> Mapping[str, Any]:
        raise EvidenceRequestError("boom")


def test_fetch_evidence_normalizes_brave_results(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test-key")
    client = FakeHttpClient(
        {
            "web": {
                "results": [
                    {
                        "title": " Example ",
                        "url": "https://example.com/page ",
                        "description": " Useful snippet. ",
                    }
                ]
            }
        }
    )

    results = fetch_evidence(" example query ", http_client=client)

    assert results == [
        Evidence(
            title="Example",
            url="https://example.com/page",
            snippet="Useful snippet.",
            source="brave",
            rank=1,
        )
    ]
    assert client.requests[0]["params"] == {"q": "example query", "count": 10}
    headers = client.requests[0]["headers"]
    assert isinstance(headers, Mapping)
    assert headers["X-Subscription-Token"] == "test-key"


def test_fetch_evidence_removes_duplicate_urls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test-key")
    client = FakeHttpClient(
        {
            "web": {
                "results": [
                    {
                        "title": "First",
                        "url": "https://example.com/page/",
                        "description": "one",
                    },
                    {
                        "title": "Duplicate",
                        "url": "https://example.com/page",
                        "description": "two",
                    },
                    {
                        "title": "Second",
                        "url": "https://example.org",
                        "description": "three",
                    },
                ]
            }
        }
    )

    results = fetch_evidence("query", http_client=client)

    assert [result.title for result in results] == ["First", "Second"]


def test_fetch_evidence_preserves_public_api_with_default_ranker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test-key")
    client = FakeHttpClient(
        {
            "web": {
                "results": [
                    {
                        "title": "Gardening calendar",
                        "url": "https://example.com/garden",
                        "description": "Plant tomatoes after the last frost.",
                    },
                    {
                        "title": "Retrieval augmented generation evaluation",
                        "url": "https://example.com/rag",
                        "description": "Metrics for answers with retrieved evidence.",
                    },
                ]
            }
        }
    )

    results = fetch_evidence("retrieval augmented generation", http_client=client)

    assert [result.url for result in results] == [
        "https://example.com/rag",
        "https://example.com/garden",
    ]
    assert [result.rank for result in results] == [1, 2]


def test_fetch_evidence_accepts_replaceable_ranker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class ReverseRanker:
        def rank(self, query: str, evidence: Sequence[Evidence]) -> list[Evidence]:
            return list(reversed(evidence))

    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test-key")
    client = FakeHttpClient(
        {
            "web": {
                "results": [
                    {
                        "title": "First",
                        "url": "https://example.com/first",
                        "description": "",
                    },
                    {
                        "title": "Second",
                        "url": "https://example.com/second",
                        "description": "",
                    },
                ]
            }
        }
    )

    results = fetch_evidence("query", http_client=client, ranker=ReverseRanker())

    assert [result.title for result in results] == ["Second", "First"]


def test_fetch_evidence_requires_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("BRAVE_SEARCH_API_KEY", raising=False)

    with pytest.raises(EvidenceConfigurationError, match="BRAVE_SEARCH_API_KEY"):
        fetch_evidence("query", http_client=FakeHttpClient())


def test_fetch_evidence_propagates_http_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test-key")

    with pytest.raises(EvidenceRequestError, match="boom"):
        fetch_evidence("query", http_client=FailingHttpClient())


@pytest.mark.parametrize(
    "response",
    [
        {"web": "not an object"},
        {"web": {"results": "not a list"}},
        {"web": {"results": ["not an object"]}},
        {"web": {"results": [{"url": "https://example.com"}]}},
        {"web": {"results": [{"title": "Example", "url": ""}]}},
        {
            "web": {
                "results": [
                    {
                        "title": "Example",
                        "url": "https://example.com",
                        "description": 42,
                    }
                ]
            }
        },
    ],
)
def test_fetch_evidence_rejects_malformed_responses(
    monkeypatch: pytest.MonkeyPatch,
    response: Mapping[str, Any],
) -> None:
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test-key")

    with pytest.raises(EvidenceResponseError):
        fetch_evidence("query", http_client=FakeHttpClient(response))
