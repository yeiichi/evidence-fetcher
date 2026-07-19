from __future__ import annotations

import tomllib

from evidence_fetcher.models import FeedbackLabel, RelevanceFeedback
from evidence_fetcher.streamlit_app import (
    _feedback_count,
    _feedback_for_url,
    _label_caption,
    _result_count,
)


def test_streamlit_is_optional_ui_extra() -> None:
    with open("pyproject.toml", "rb") as pyproject:
        metadata = tomllib.load(pyproject)

    assert metadata["project"]["dependencies"] == []
    assert "streamlit>=1.37" in metadata["project"]["optional-dependencies"]["ui"]


def test_streamlit_count_labels_are_pluralized() -> None:
    assert _feedback_count(0) == "0 items"
    assert _feedback_count(1) == "1 item"
    assert _feedback_count(2) == "2 items"
    assert _result_count(1) == "1 new result"
    assert _result_count(3) == "3 new results"


def test_streamlit_feedback_caption_uses_latest_label() -> None:
    feedback = [
        RelevanceFeedback("https://example.com/one", FeedbackLabel.MORE),
        RelevanceFeedback("https://example.com/one", FeedbackLabel.LESS),
    ]

    assert _feedback_for_url("https://example.com/one", feedback) == FeedbackLabel.LESS
    assert _feedback_for_url("https://example.com/missing", feedback) is None
    assert _label_caption(FeedbackLabel.LESS) == "less"
    assert _label_caption(None) == "unmarked"
