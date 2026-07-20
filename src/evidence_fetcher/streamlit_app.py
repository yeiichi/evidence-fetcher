"""Optional Streamlit UI for interactive evidence review."""

from __future__ import annotations

from collections.abc import Sequence
from importlib import import_module
from typing import Any

from evidence_fetcher import fetch_evidence
from evidence_fetcher.exceptions import EvidenceFetcherError
from evidence_fetcher.models import Evidence, FeedbackLabel, SearchSession
from evidence_fetcher.refinement import TfidfQueryRefiner

_SESSION_KEY = "evidence_fetcher_session"
_INSTRUCTION_TEXT = (
    "Use the sidebar to search, then mark results to teach the reranker what to "
    "prioritize."
)
_DOCS_LINK_TEXT = (
    "Read the full documentation: "
    "[evidence-fetcher docs](https://evidence-fetcher.readthedocs.io/en/latest/)."
)
_RESULT_ACTIONS_TEXT = (
    "After marking results, rerank the current list or expand the search with a "
    "feedback-refined query."
)
_RERANK_HELP = "Reorder the current results using the feedback you marked below."
_EXPAND_HELP = (
    "Create a refined query from your feedback, fetch more results, and rerank "
    "the expanded list."
)


def main() -> None:
    """Run the optional Streamlit app."""
    st = _load_streamlit()
    st.set_page_config(page_title="evidence-fetcher", layout="wide")
    st.title("Evidence Fetcher")
    st.caption("Interactive relevance feedback for Brave evidence search.")
    st.caption(_INSTRUCTION_TEXT)
    st.markdown(_DOCS_LINK_TEXT)

    with st.sidebar:
        st.header("Search")
        query = st.text_input(
            "Query",
            value="retrieval augmented generation evaluation",
        )
        limit = st.number_input(
            "Limit",
            min_value=1,
            max_value=50,
            value=10,
            step=1,
        )
        if st.button("Search", type="primary"):
            _search(st, query, int(limit))

    session = _get_session(st)
    if session is None:
        st.info("Run a search to review evidence results.")
        return

    _render_session(st, session, int(limit))


def _load_streamlit() -> Any:
    try:
        return import_module("streamlit")
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Streamlit UI requires the optional 'ui' extra: "
            "pip install 'evidence-fetcher[ui]'"
        ) from exc


def _search(st: Any, query: str, limit: int) -> None:
    try:
        evidence = fetch_evidence(query, limit=limit)
    except (EvidenceFetcherError, ValueError) as exc:
        st.error(str(exc))
        return

    st.session_state[_SESSION_KEY] = SearchSession(
        query=query.strip(),
        candidates=tuple(evidence),
        ranked_results=tuple(evidence),
    )


def _get_session(st: Any) -> SearchSession | None:
    session = st.session_state.get(_SESSION_KEY)
    if isinstance(session, SearchSession):
        return session
    return None


def _render_session(st: Any, session: SearchSession, limit: int) -> None:
    if not session.ranked_results:
        st.info("No evidence results found.")
        return

    result_count = len(session.ranked_results)
    feedback_count = len(session.feedback)
    metric_cols = st.columns(3)
    metric_cols[0].metric("Results", result_count)
    metric_cols[1].metric("Feedback", _feedback_count(feedback_count))
    metric_cols[2].metric("Candidates", len(session.candidates))

    st.caption(_RESULT_ACTIONS_TEXT)
    action_cols = st.columns([1, 1, 4])
    if action_cols[0].button(
        "Rerank results",
        help=_RERANK_HELP,
        icon=":material/sort:",
    ):
        _save_session(st, session.rerank())
        st.rerun()
    if action_cols[1].button(
        "Expand search",
        help=_EXPAND_HELP,
        icon=":material/travel_explore:",
    ):
        _expand(st, session, limit)

    for index, item in enumerate(session.ranked_results, start=1):
        _render_evidence(st, item, index=index, session=session)


def _expand(st: Any, session: SearchSession, limit: int) -> None:
    refiner = TfidfQueryRefiner()
    try:
        refined_query = refiner.refine(
            session.query,
            session.candidates,
            session.feedback,
        )
    except ValueError as exc:
        st.warning(str(exc))
        return

    st.caption(f"Refined query: {refined_query}")
    try:
        new_evidence = fetch_evidence(refined_query, limit=limit)
    except (EvidenceFetcherError, ValueError) as exc:
        st.error(str(exc))
        return

    before_count = len(session.candidates)
    updated = session.with_evidence(new_evidence).rerank()
    _save_session(st, updated)
    st.success(f"Added {_result_count(len(updated.candidates) - before_count)}.")
    st.rerun()


def _render_evidence(
    st: Any,
    evidence: Evidence,
    *,
    index: int,
    session: SearchSession,
) -> None:
    label = _feedback_for_url(evidence.url, session.feedback)
    with st.container(border=True):
        st.subheader(f"{index}. {evidence.title}")
        st.caption(evidence.url)
        if evidence.snippet:
            st.write(evidence.snippet)
        st.caption(f"Marked: {_label_caption(label)}")

        columns = st.columns(4)
        for column, feedback_label in zip(
            columns,
            (
                FeedbackLabel.MORE,
                FeedbackLabel.LESS,
                FeedbackLabel.IRRELEVANT,
                FeedbackLabel.UNSURE,
            ),
            strict=True,
        ):
            if column.button(
                feedback_label.value,
                key=f"feedback-{index}-{feedback_label.value}",
                type=_feedback_button_type(label, feedback_label),
            ):
                _save_session(st, session.with_feedback(evidence.url, feedback_label))
                st.rerun()


def _save_session(st: Any, session: SearchSession) -> None:
    st.session_state[_SESSION_KEY] = session


def _feedback_for_url(
    url: str,
    feedback: Sequence[object],
) -> FeedbackLabel | None:
    for item in reversed(feedback):
        if getattr(item, "url", None) == url:
            label = getattr(item, "label", None)
            if isinstance(label, FeedbackLabel):
                return label
    return None


def _feedback_count(count: int) -> str:
    return f"{count} item" if count == 1 else f"{count} items"


def _result_count(count: int) -> str:
    return f"{count} new result" if count == 1 else f"{count} new results"


def _label_caption(label: FeedbackLabel | None) -> str:
    if label is None:
        return "unmarked"
    return label.value


def _feedback_button_type(
    selected_label: FeedbackLabel | None,
    button_label: FeedbackLabel,
) -> str:
    if selected_label == button_label:
        return "primary"
    return "secondary"


if __name__ == "__main__":
    main()
