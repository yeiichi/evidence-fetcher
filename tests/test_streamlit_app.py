from __future__ import annotations

import runpy
import sys
import tomllib
from typing import Any

from evidence_fetcher.models import FeedbackLabel, RelevanceFeedback
from evidence_fetcher.streamlit_app import (
    _DOCS_LINK_TEXT,
    _INSTRUCTION_TEXT,
    _feedback_button_type,
    _feedback_count,
    _feedback_for_url,
    _label_caption,
    _result_count,
)
from evidence_fetcher.streamlit_launcher import _app_path


class _FakeSidebar:
    def __init__(self, app: _FakeStreamlit) -> None:
        self._app = app

    def __enter__(self) -> _FakeStreamlit:
        return self._app

    def __exit__(self, *args: object) -> None:
        return None


class _FakeStreamlit:
    def __init__(self) -> None:
        self.sidebar = _FakeSidebar(self)
        self.session_state: dict[str, object] = {}
        self.caption_messages: list[str] = []
        self.info_messages: list[str] = []
        self.markdown_messages: list[str] = []

    def __getattr__(self, _name: str) -> Any:
        return self._noop

    def _noop(self, *args: object, **kwargs: object) -> None:
        return None

    def text_input(self, _label: str, *, value: str) -> str:
        return value

    def number_input(self, _label: str, **kwargs: object) -> object:
        return kwargs["value"]

    def button(self, _label: str, **_kwargs: object) -> bool:
        return False

    def caption(self, message: str) -> None:
        self.caption_messages.append(message)

    def info(self, message: str) -> None:
        self.info_messages.append(message)

    def markdown(self, message: str) -> None:
        self.markdown_messages.append(message)


def test_streamlit_is_optional_ui_extra() -> None:
    with open("pyproject.toml", "rb") as pyproject:
        metadata = tomllib.load(pyproject)

    assert metadata["project"]["dependencies"] == []
    assert "streamlit>=1.37" in metadata["project"]["optional-dependencies"]["ui"]


def test_streamlit_script_invokes_main_when_run_directly(monkeypatch: Any) -> None:
    fake_streamlit = _FakeStreamlit()
    monkeypatch.setitem(sys.modules, "streamlit", fake_streamlit)

    runpy.run_path(str(_app_path()), run_name="__main__")

    assert _INSTRUCTION_TEXT in fake_streamlit.caption_messages
    assert _DOCS_LINK_TEXT in fake_streamlit.markdown_messages
    assert fake_streamlit.info_messages == ["Run a search to review evidence results."]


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


def test_streamlit_feedback_button_type_marks_selected_label() -> None:
    assert _feedback_button_type(FeedbackLabel.MORE, FeedbackLabel.MORE) == "primary"
    assert _feedback_button_type(FeedbackLabel.MORE, FeedbackLabel.LESS) == "secondary"
    assert _feedback_button_type(None, FeedbackLabel.MORE) == "secondary"
