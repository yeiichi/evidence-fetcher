from __future__ import annotations

import json

import pytest

from evidence_fetcher.cli import main
from evidence_fetcher.exceptions import EvidenceConfigurationError, EvidenceRequestError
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


def test_interactive_starts_loop(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(["search query", "--interactive"], input_func=_inputs("done"))

    assert exit_code == 0
    assert "Interactive relevance feedback." in capsys.readouterr().out


def test_interactive_more_then_show_updates_ranking(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = 0

    def fake_fetch_evidence(query: str, *, limit: int) -> list[Evidence]:
        nonlocal calls
        calls += 1
        return _interactive_evidence()

    monkeypatch.setattr("evidence_fetcher.cli.fetch_evidence", fake_fetch_evidence)

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "show", "done"),
    )

    output = capsys.readouterr().out
    updated = output.split("Updated ranking from accumulated feedback:", maxsplit=1)[1]
    assert exit_code == 0
    assert "1. Python packaging guide" in updated
    assert calls == 1


def test_interactive_accepts_multiple_result_numbers(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 1 3", "done"),
    )

    assert exit_code == 0
    assert "recorded more: 1 3" in capsys.readouterr().out


def test_interactive_accumulates_feedback_across_commands(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "irrelevant 3", "show", "done"),
    )

    output = capsys.readouterr().out
    updated = output.split("Updated ranking from accumulated feedback:", maxsplit=1)[1]
    assert exit_code == 0
    assert "recorded more: 2" in output
    assert "recorded irrelevant: 3" in output
    assert updated.index("Python packaging guide") < updated.index("Gardening calendar")


def test_interactive_invalid_command_does_not_terminate(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("wat", "", "done"),
    )

    assert exit_code == 0
    assert "error: unknown command: wat" in capsys.readouterr().out


def test_interactive_rejects_out_of_range_positions(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 99", "done"),
    )

    assert exit_code == 0
    assert "error: result number out of range: 99" in capsys.readouterr().out


def test_interactive_handles_duplicate_positions_consistently(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 1 1 2", "done"),
    )

    assert exit_code == 0
    assert "recorded more: 1 2" in capsys.readouterr().out


def test_interactive_help_displays_commands(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("help", "done"),
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "more N..." in output
    assert "expand" in output
    assert "show" in output
    assert "done" in output


def test_interactive_accepts_help_alias(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("?", "q"),
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Commands:" in output
    assert "help, ?" in output


def test_interactive_accepts_rerank_alias(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "rerank", "quit"),
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Updated ranking from accumulated feedback:" in output


def test_interactive_prompt_shows_result_and_feedback_counts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prompts: list[str] = []
    commands = iter(("more 2", "done"))

    def input_func(prompt: str) -> str:
        prompts.append(prompt)
        return next(commands)

    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(["search query", "--interactive"], input_func=input_func)

    assert exit_code == 0
    assert prompts == [
        "[3 results, 0 feedback items] > ",
        "[3 results, 1 feedback item] > ",
    ]


def test_interactive_empty_results_exits_explicitly(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail_input(prompt: str) -> str:
        raise AssertionError("input should not be requested")

    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: [],
    )

    exit_code = main(["search query", "--interactive"], input_func=fail_input)

    assert exit_code == 0
    assert capsys.readouterr().out == "No evidence results found.\n"


def test_interactive_done_exits_successfully(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    assert main(["search query", "--interactive"], input_func=_inputs("done")) == 0


def test_interactive_eof_exits_cleanly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def eof_input(prompt: str) -> str:
        raise EOFError

    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    assert main(["search query", "--interactive"], input_func=eof_input) == 0


def test_interactive_json_combination_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail_fetch_evidence(query: str, *, limit: int) -> list[Evidence]:
        raise AssertionError("fetch_evidence should not be called")

    monkeypatch.setattr("evidence_fetcher.cli.fetch_evidence", fail_fetch_evidence)

    exit_code = main(["search query", "--interactive", "--format", "json"])

    assert exit_code == 2
    assert "--interactive cannot be combined" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("more", "more requires at least one result number"),
        ("less abc", "not a result number: abc"),
        ("irrelevant 0", "result number must be positive: 0"),
        ("unsure -1", "result number must be positive: -1"),
        ("show 1", "show does not accept result numbers"),
        ("expand 1", "expand does not accept result numbers"),
    ],
)
def test_interactive_reports_invalid_feedback_input(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    line: str,
    message: str,
) -> None:
    monkeypatch.setattr(
        "evidence_fetcher.cli.fetch_evidence",
        lambda query, *, limit: _interactive_evidence(),
    )

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs(line, "done"),
    )

    assert exit_code == 0
    assert f"error: {message}" in capsys.readouterr().out


def test_interactive_expand_performs_one_additional_provider_call(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[str] = []

    def fetcher(query: str, limit: int) -> list[Evidence]:
        calls.append(query)
        if len(calls) == 1:
            return _interactive_evidence()
        return _expanded_evidence()

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "expand", "done"),
        fetch_func=fetcher,
    )

    assert exit_code == 0
    assert len(calls) == 2
    assert calls[1] != "search query"
    assert "Searching with refined query:" in capsys.readouterr().out


def test_interactive_feedback_show_help_and_invalid_do_not_retrieve() -> None:
    calls = 0

    def fetcher(query: str, limit: int) -> list[Evidence]:
        nonlocal calls
        calls += 1
        return _interactive_evidence()

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "show", "help", "wat", "done"),
        fetch_func=fetcher,
    )

    assert exit_code == 0
    assert calls == 1


def test_interactive_refined_query_is_displayed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fetcher(query: str, limit: int) -> list[Evidence]:
        return _interactive_evidence() if query == "search query" else []

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "expand", "done"),
        fetch_func=fetcher,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Searching with refined query:\nsearch query" in output
    assert "packaging" in output


def test_interactive_new_results_appear_after_expansion(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = 0

    def fetcher(query: str, limit: int) -> list[Evidence]:
        nonlocal calls
        calls += 1
        return _interactive_evidence() if calls == 1 else _expanded_evidence()

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "expand", "done"),
        fetch_func=fetcher,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Added 2 new results." in output
    assert "Packaging benchmark" in output


def test_interactive_duplicate_expansion_results_are_not_displayed_twice(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = 0

    def fetcher(query: str, limit: int) -> list[Evidence]:
        nonlocal calls
        calls += 1
        if calls == 1:
            return _interactive_evidence()
        return [
            _interactive_evidence()[0],
            Evidence(
                title="New packaging",
                url="https://example.com/new-packaging",
                snippet="Packaging benchmark evidence.",
                source="brave",
            ),
        ]

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "expand", "done"),
        fetch_func=fetcher,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Added 1 new result." in output
    assert output.count("https://example.com/tutorial") == 2


def test_interactive_zero_new_results_is_handled(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = 0

    def fetcher(query: str, limit: int) -> list[Evidence]:
        nonlocal calls
        calls += 1
        return _interactive_evidence()

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "expand", "done"),
        fetch_func=fetcher,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Added 0 new results." in output


def test_interactive_provider_failure_preserves_session(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = 0

    def fetcher(query: str, limit: int) -> list[Evidence]:
        nonlocal calls
        calls += 1
        if calls == 1:
            return _interactive_evidence()
        raise EvidenceRequestError("boom")

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "expand", "show", "done"),
        fetch_func=fetcher,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "error: expansion failed: boom" in output
    updated = output.split("Updated ranking from accumulated feedback:", maxsplit=1)[1]
    assert "1. Python packaging guide" in updated


def test_interactive_repeated_expand_commands_work(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = 0

    def fetcher(query: str, limit: int) -> list[Evidence]:
        nonlocal calls
        calls += 1
        if calls == 1:
            return _interactive_evidence()
        if calls == 2:
            return _expanded_evidence()
        return [
            Evidence(
                title="Second expansion",
                url="https://example.com/second-expansion",
                snippet="More packaging benchmark evidence.",
                source="brave",
            )
        ]

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("more 2", "expand", "expand", "done"),
        fetch_func=fetcher,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert calls == 3
    assert "Second expansion" in output


def test_interactive_expand_without_feedback_is_explicit(
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls = 0

    def fetcher(query: str, limit: int) -> list[Evidence]:
        nonlocal calls
        calls += 1
        return _interactive_evidence()

    exit_code = main(
        ["search query", "--interactive"],
        input_func=_inputs("expand", "done"),
        fetch_func=fetcher,
    )

    assert exit_code == 0
    assert calls == 1
    assert "error: relevant feedback is needed" in capsys.readouterr().out


def _inputs(*lines: str):
    values = iter(lines)

    def input_func(prompt: str) -> str:
        return next(values)

    return input_func


def _interactive_evidence() -> list[Evidence]:
    return [
        Evidence(
            title="Python tutorial",
            url="https://example.com/tutorial",
            snippet="Language syntax and beginner examples.",
            source="brave",
            rank=1,
        ),
        Evidence(
            title="Python packaging guide",
            url="https://example.com/packaging",
            snippet="Build wheels and publish Python distributions.",
            source="brave",
            rank=2,
        ),
        Evidence(
            title="Gardening calendar",
            url="https://example.com/gardening",
            snippet="Plant tomatoes after the last frost.",
            source="brave",
            rank=3,
        ),
    ]


def _expanded_evidence() -> list[Evidence]:
    return [
        Evidence(
            title="Packaging benchmark",
            url="https://example.com/packaging-benchmark",
            snippet="Benchmark evidence for Python packaging workflows.",
            source="brave",
        ),
        Evidence(
            title="Wheel distribution guide",
            url="https://example.com/wheels",
            snippet="Build wheels and source distributions for packaging.",
            source="brave",
        ),
    ]
