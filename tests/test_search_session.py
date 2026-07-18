from __future__ import annotations

from evidence_fetcher.models import Evidence, FeedbackLabel, SearchSession


def test_session_expansion_merges_new_evidence() -> None:
    session = _session()

    expanded = session.with_evidence(
        (
            Evidence(
                title="New",
                url="https://example.com/new",
                snippet="new result",
                source="test",
            ),
        )
    )

    assert [item.url for item in expanded.candidates] == [
        "https://example.com/one",
        "https://example.com/new",
    ]


def test_session_expansion_does_not_add_duplicate_urls() -> None:
    session = _session()

    expanded = session.with_evidence(
        (
            Evidence(
                title="Duplicate",
                url="https://example.com/one/",
                snippet="duplicate result",
                source="test",
            ),
        )
    )

    assert expanded.candidates == session.candidates


def test_existing_feedback_survives_expansion() -> None:
    session = _session().with_feedback(
        "https://example.com/one",
        FeedbackLabel.MORE,
    )

    expanded = session.with_evidence(
        (
            Evidence(
                title="New",
                url="https://example.com/new",
                snippet="new result",
                source="test",
            ),
        )
    )

    assert expanded.feedback == session.feedback


def test_feedback_remains_attached_to_matching_url() -> None:
    session = _session().with_feedback(
        "https://example.com/one/",
        FeedbackLabel.MORE,
    )

    assert session.feedback[0].url == "https://example.com/one"


def test_repeated_expansion_remains_deterministic() -> None:
    session = _session()
    new_evidence = (
        Evidence(
            title="New",
            url="https://example.com/new",
            snippet="new result",
            source="test",
        ),
    )

    expanded = session.with_evidence(new_evidence).with_evidence(new_evidence)

    assert [item.url for item in expanded.candidates] == [
        "https://example.com/one",
        "https://example.com/new",
    ]


def _session() -> SearchSession:
    evidence = (
        Evidence(
            title="One",
            url="https://example.com/one",
            snippet="first result",
            source="test",
        ),
    )
    return SearchSession(
        query="query",
        candidates=evidence,
        ranked_results=evidence,
    )
