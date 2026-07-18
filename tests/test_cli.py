from __future__ import annotations

import json

import pytest

from evidence_fetcher.cli import main
from evidence_fetcher.exceptions import EvidenceConfigurationError
from evidence_fetcher.models import Evidence


def test_cli_outputs_readable_text(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fake_fetch_evidence(query: str, *, limit: int) -> list[Evidence]:
        assert query == "search query"
        assert limit == 10
        return [
            Evidence(
                title="Result",
                url="https://example.com",
                snippet="Snippet",
                source="brave",
                rank=1,
            )
        ]

    monkeypatch.setattr("evidence_fetcher.cli.fetch_evidence", fake_fetch_evidence)

    exit_code = main(["search query"])

    assert exit_code == 0
    assert capsys.readouterr().out == (
        "1. Result\n"
        "   https://example.com\n"
        "   Snippet\n"
    )


def test_cli_outputs_json(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: [
            Evidence(
                title="Result",
                url="https://example.com",
                snippet="Snippet",
                source="brave",
                rank=1,
            )
        ],
    )

    exit_code = main(["search query", "--format", "json", "--limit", "1"])

    assert exit_code == 0
    assert json.loads(capsys.readouterr().out) == [
        {
            "title": "Result",
            "url": "https://example.com",
            "snippet": "Snippet",
            "source": "brave",
            "rank": 1,
        }
    ]


def test_cli_accepts_existing_text_and_json_invocations(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[tuple[str, int]] = []

    def fake_fetch_evidence(query: str, *, limit: int) -> list[Evidence]:
        calls.append((query, limit))
        return []

    monkeypatch.setattr("evidence_fetcher.cli.fetch_evidence", fake_fetch_evidence)

    assert main(["search query"]) == 0
    assert main(["search query", "--format", "json"]) == 0

    assert calls == [("search query", 10), ("search query", 10)]
    assert capsys.readouterr().out == "[]\n"


def test_cli_reports_package_errors(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fake_fetch_evidence(query: str, *, limit: int) -> list[Evidence]:
        raise EvidenceConfigurationError("missing key")

    monkeypatch.setattr("evidence_fetcher.cli.fetch_evidence", fake_fetch_evidence)

    exit_code = main(["search query"])

    assert exit_code == 1
    assert capsys.readouterr().err == "evidence-fetcher: missing key\n"
