from __future__ import annotations

import pytest

from evidence_fetcher.models import Evidence, FeedbackLabel, RelevanceFeedback
from evidence_fetcher.refinement import TfidfQueryRefiner


def test_positive_feedback_contributes_useful_terms() -> None:
    refiner = TfidfQueryRefiner(max_terms=3)

    refined = refiner.refine(
        "retrieval augmented generation evaluation",
        _refinement_evidence(),
        [
            RelevanceFeedback(
                url="https://example.com/rag",
                label=FeedbackLabel.MORE,
            )
        ],
    )

    assert refined.startswith("retrieval augmented generation evaluation ")
    assert "benchmark" in refined
    assert "faithfulness" in refined


def test_irrelevant_feedback_suppresses_associated_terms() -> None:
    refiner = TfidfQueryRefiner(max_terms=4)

    refined = refiner.refine(
        "retrieval augmented generation evaluation",
        _refinement_evidence(),
        [
            RelevanceFeedback(
                url="https://example.com/rag",
                label=FeedbackLabel.MORE,
            ),
            RelevanceFeedback(
                url="https://example.com/spam",
                label=FeedbackLabel.IRRELEVANT,
            ),
        ],
    )

    assert "coupons" not in refined
    assert "shopping" not in refined


def test_less_feedback_suppresses_associated_terms() -> None:
    refiner = TfidfQueryRefiner(max_terms=10)

    refined = refiner.refine(
        "retrieval augmented generation evaluation",
        _refinement_evidence(),
        [
            RelevanceFeedback(
                url="https://example.com/rag",
                label=FeedbackLabel.MORE,
            ),
            RelevanceFeedback(
                url="https://example.com/spam",
                label=FeedbackLabel.LESS,
            ),
        ],
    )

    assert "coupons" not in refined
    assert "shopping" not in refined
    assert "discounts" not in refined


def test_unsure_feedback_does_not_influence_refinement() -> None:
    refiner = TfidfQueryRefiner(max_terms=4)
    evidence = _refinement_evidence()
    positive = [
        RelevanceFeedback("https://example.com/rag", FeedbackLabel.MORE),
    ]
    with_unsure = [
        *positive,
        RelevanceFeedback("https://example.com/grounded", FeedbackLabel.UNSURE),
    ]

    assert refiner.refine("rag evaluation", evidence, with_unsure) == refiner.refine(
        "rag evaluation",
        evidence,
        positive,
    )


def test_original_query_terms_are_not_duplicated() -> None:
    refiner = TfidfQueryRefiner(max_terms=4)

    refined = refiner.refine(
        "retrieval benchmark",
        _refinement_evidence(),
        [
            RelevanceFeedback(
                url="https://example.com/rag",
                label=FeedbackLabel.MORE,
            )
        ],
    )

    assert refined.split().count("retrieval") == 1
    assert refined.split().count("benchmark") == 1


def test_term_selection_is_deterministic() -> None:
    refiner = TfidfQueryRefiner(max_terms=3)
    evidence = _refinement_evidence()
    feedback = [
        RelevanceFeedback("https://example.com/rag", FeedbackLabel.MORE),
        RelevanceFeedback("https://example.com/grounded", FeedbackLabel.RELEVANT),
    ]

    first = refiner.refine("rag evaluation", evidence, feedback)
    second = refiner.refine("rag evaluation", evidence, feedback)

    assert first == second


def test_minimal_evidence_text_is_handled() -> None:
    refiner = TfidfQueryRefiner()

    with pytest.raises(ValueError, match="did not produce expansion terms"):
        refiner.refine(
            "query",
            [
                Evidence(
                    title="",
                    url="https://example.com/empty",
                    snippet="",
                    source="test",
                )
            ],
            [RelevanceFeedback("https://example.com/empty", FeedbackLabel.MORE)],
        )


def test_no_feedback_behavior_is_explicit() -> None:
    refiner = TfidfQueryRefiner()

    with pytest.raises(ValueError, match="relevant feedback is needed"):
        refiner.refine("rag evaluation", _refinement_evidence(), [])


def test_only_unsure_feedback_behavior_is_explicit() -> None:
    refiner = TfidfQueryRefiner()

    with pytest.raises(ValueError, match="relevant feedback is needed"):
        refiner.refine(
            "rag evaluation",
            _refinement_evidence(),
            [
                RelevanceFeedback(
                    "https://example.com/rag",
                    FeedbackLabel.UNSURE,
                )
            ],
        )


def _refinement_evidence() -> list[Evidence]:
    return [
        Evidence(
            title="RAG evaluation benchmark",
            url="https://example.com/rag",
            snippet="Faithfulness benchmark for retrieval groundedness evaluation.",
            source="test",
        ),
        Evidence(
            title="Grounded answer metrics",
            url="https://example.com/grounded",
            snippet="Groundedness and citation metrics for answer evaluation.",
            source="test",
        ),
        Evidence(
            title="Shopping coupons",
            url="https://example.com/spam",
            snippet="Coupons and shopping discounts unrelated to evaluation.",
            source="test",
        ),
    ]
