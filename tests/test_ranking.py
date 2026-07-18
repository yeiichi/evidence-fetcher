from __future__ import annotations

from evidence_fetcher.models import Evidence
from evidence_fetcher.ranking import TfidfEvidenceRanker


def test_tfidf_ranking_is_deterministic() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = [
        Evidence(
            title="Python packaging",
            url="https://example.com/packaging",
            snippet="Build wheels and source distributions",
            source="test",
            rank=2,
        ),
        Evidence(
            title="Python packaging",
            url="https://example.com/packaging-guide",
            snippet="Build wheels and source distributions",
            source="test",
            rank=1,
        ),
    ]

    first = ranker.rank("python packaging", evidence)
    second = ranker.rank("python packaging", evidence)

    assert first == second
    assert [item.url for item in first] == [
        "https://example.com/packaging",
        "https://example.com/packaging-guide",
    ]
    assert [item.rank for item in first] == [1, 2]


def test_tfidf_ranks_relevant_evidence_above_unrelated_evidence() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = [
        Evidence(
            title="Gardening calendar",
            url="https://example.com/garden",
            snippet="Plant tomatoes after the last frost.",
            source="test",
            rank=1,
        ),
        Evidence(
            title="Retrieval augmented generation evaluation",
            url="https://example.com/rag",
            snippet="Metrics for evaluating generated answers with retrieved evidence.",
            source="test",
            rank=2,
        ),
    ]

    ranked = ranker.rank("retrieval augmented generation evaluation", evidence)

    assert ranked[0].url == "https://example.com/rag"
    assert [item.rank for item in ranked] == [1, 2]


def test_tfidf_handles_empty_or_minimal_text_fields() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = [
        Evidence(
            title="",
            url="https://example.com/empty",
            snippet="",
            source="test",
            rank=None,
        ),
        Evidence(
            title="Relevant",
            url="https://example.com/relevant",
            snippet="",
            source="test",
            rank=None,
        ),
    ]

    ranked = ranker.rank("relevant", evidence)

    assert ranked[0].url == "https://example.com/relevant"
    assert [item.rank for item in ranked] == [1, 2]
