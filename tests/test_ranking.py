from __future__ import annotations

import pytest

from evidence_fetcher.models import (
    Evidence,
    FeedbackLabel,
    RelevanceFeedback,
    SearchSession,
)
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


def test_rerank_without_feedback_matches_ordinary_ranking() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = _feedback_evidence()

    ranked = ranker.rank("python tutorial", evidence)
    reranked = ranker.rerank("python tutorial", evidence, [])

    assert reranked == ranked


def test_positive_feedback_raises_related_result() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = _feedback_evidence()

    ranked = ranker.rank("python tutorial", evidence)
    reranked = ranker.rerank(
        "python tutorial",
        ranked,
        [
            RelevanceFeedback(
                url="https://example.com/packaging",
                label=FeedbackLabel.MORE,
            )
        ],
    )

    assert [item.url for item in ranked].index("https://example.com/packaging") > 0
    assert reranked[0].url == "https://example.com/packaging"


def test_negative_feedback_lowers_related_result() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = _feedback_evidence()

    ranked = ranker.rank("python packaging", evidence)
    reranked = ranker.rerank(
        "python packaging",
        ranked,
        [
            RelevanceFeedback(
                url="https://example.com/packaging",
                label=FeedbackLabel.IRRELEVANT,
            )
        ],
    )

    assert ranked[0].url == "https://example.com/packaging"
    assert [item.url for item in reranked].index("https://example.com/packaging") > 0


def test_less_feedback_lowers_related_result_less_strongly() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = _feedback_evidence()

    ranked = ranker.rank("python packaging", evidence)
    reranked = ranker.rerank(
        "python packaging",
        ranked,
        [
            RelevanceFeedback(
                url="https://example.com/packaging",
                label=FeedbackLabel.LESS,
            )
        ],
    )

    assert ranked[0].url == "https://example.com/packaging"
    assert [item.url for item in reranked].index("https://example.com/packaging") > 0


def test_unsure_feedback_does_not_materially_alter_ranking() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = _feedback_evidence()
    ranked = ranker.rank("python tutorial", evidence)

    reranked = ranker.rerank(
        "python tutorial",
        ranked,
        [
            RelevanceFeedback(
                url="https://example.com/packaging",
                label=FeedbackLabel.UNSURE,
            )
        ],
    )

    assert reranked == ranked


def test_search_session_accumulates_feedback_and_reranks() -> None:
    ranker = TfidfEvidenceRanker()
    ranked = ranker.rank("python tutorial", _feedback_evidence())
    session = SearchSession(
        query="python tutorial",
        candidates=tuple(ranked),
        ranked_results=tuple(ranked),
    )

    updated = (
        session.with_feedback("https://example.com/packaging", FeedbackLabel.MORE)
        .with_feedback("https://example.com/gardening", FeedbackLabel.IRRELEVANT)
        .rerank(ranker)
    )

    assert session.feedback == ()
    assert [item.label for item in updated.feedback] == [
        FeedbackLabel.MORE,
        FeedbackLabel.IRRELEVANT,
    ]
    assert updated.ranked_results[0].url == "https://example.com/packaging"


def test_feedback_for_unknown_evidence_is_rejected() -> None:
    session = SearchSession(
        query="python tutorial",
        candidates=tuple(_feedback_evidence()),
        ranked_results=tuple(_feedback_evidence()),
    )

    with pytest.raises(ValueError, match="feedback URL"):
        session.with_feedback("https://example.com/missing", FeedbackLabel.MORE)


def test_ranker_rejects_unknown_feedback_url() -> None:
    ranker = TfidfEvidenceRanker()

    with pytest.raises(ValueError, match="feedback URL"):
        ranker.rerank(
            "python tutorial",
            _feedback_evidence(),
            [
                RelevanceFeedback(
                    url="https://example.com/missing",
                    label=FeedbackLabel.MORE,
                )
            ],
        )


def test_reranking_is_deterministic() -> None:
    ranker = TfidfEvidenceRanker()
    evidence = _feedback_evidence()
    feedback = [
        RelevanceFeedback(
            url="https://example.com/packaging",
            label=FeedbackLabel.MORE,
        ),
        RelevanceFeedback(
            url="https://example.com/gardening",
            label=FeedbackLabel.IRRELEVANT,
        ),
    ]

    first = ranker.rerank("python tutorial", evidence, feedback)
    second = ranker.rerank("python tutorial", evidence, feedback)

    assert first == second


def _feedback_evidence() -> list[Evidence]:
    return [
        Evidence(
            title="Python tutorial",
            url="https://example.com/tutorial",
            snippet="Language syntax and beginner examples.",
            source="test",
            rank=1,
        ),
        Evidence(
            title="Python packaging guide",
            url="https://example.com/packaging",
            snippet="Build wheels and publish Python distributions.",
            source="test",
            rank=2,
        ),
        Evidence(
            title="Gardening calendar",
            url="https://example.com/gardening",
            snippet="Plant tomatoes after the last frost.",
            source="test",
            rank=3,
        ),
    ]
