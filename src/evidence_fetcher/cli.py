"""Command-line interface for evidence-fetcher."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TextIO

from evidence_fetcher import fetch_evidence
from evidence_fetcher.exceptions import EvidenceFetcherError
from evidence_fetcher.models import Evidence, FeedbackLabel, SearchSession
from evidence_fetcher.refinement import QueryRefiner, TfidfQueryRefiner

_FEEDBACK_COMMANDS = {
    "more": FeedbackLabel.MORE,
    "less": FeedbackLabel.LESS,
    "irrelevant": FeedbackLabel.IRRELEVANT,
    "unsure": FeedbackLabel.UNSURE,
}

_HELP_TEXT = """Commands:
  more N...        mark displayed results as more relevant
  less N...        mark displayed results as less relevant
  irrelevant N...  mark displayed results as irrelevant
  unsure N...      record uncertainty without changing ranking
  show, rerank     rerank using accumulated feedback and show results
  expand           search once with a refined query and merge new results
  help, ?          show this help
  done, quit, exit, q  exit the session
"""


_COMMAND_ALIASES = {
    "?": "help",
    "exit": "done",
    "q": "done",
    "quit": "done",
    "rerank": "show",
}


@dataclass(frozen=True, slots=True)
class _FeedbackCommand:
    label: FeedbackLabel
    positions: tuple[int, ...]


def main(
    argv: Sequence[str] | None = None,
    *,
    input_func: Callable[[str], str] | None = None,
    fetch_func: Callable[[str, int], list[Evidence]] | None = None,
    output: TextIO | None = None,
    error: TextIO | None = None,
) -> int:
    out = output if output is not None else sys.stdout
    err = error if error is not None else sys.stderr
    evidence_fetcher = fetch_func if fetch_func is not None else _fetch_evidence
    parser = argparse.ArgumentParser(prog="evidence-fetcher")
    parser.add_argument("query", help="search query")
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="maximum number of evidence results",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="review results and provide local relevance feedback",
    )
    args = parser.parse_args(argv)

    if args.interactive and args.format == "json":
        print(
            "evidence-fetcher: --interactive cannot be combined with --format json",
            file=err,
        )
        return 2

    try:
        evidence = evidence_fetcher(args.query, args.limit)
    except (EvidenceFetcherError, ValueError) as exc:
        print(f"evidence-fetcher: {exc}", file=err)
        return 1

    if args.interactive:
        session = SearchSession(
            query=args.query.strip(),
            candidates=tuple(evidence),
            ranked_results=tuple(evidence),
        )
        return _run_interactive_session(
            session,
            input_func=input_func if input_func is not None else input,
            fetch_func=evidence_fetcher,
            limit=args.limit,
            output=out,
        )

    if args.format == "json":
        print(json.dumps([item.to_dict() for item in evidence], indent=2), file=out)
    else:
        _print_evidence(evidence, output=out)

    return 0


def _run_interactive_session(
    session: SearchSession,
    *,
    input_func: Callable[[str], str],
    fetch_func: Callable[[str, int], list[Evidence]],
    limit: int,
    output: TextIO,
    query_refiner: QueryRefiner | None = None,
) -> int:
    current = session.ranked_results
    refiner = query_refiner if query_refiner is not None else TfidfQueryRefiner()
    if not current:
        print("No evidence results found.", file=output)
        return 0

    print("Interactive relevance feedback. Type 'help' for commands.", file=output)
    _print_evidence(current, output=output, presentation_numbers=True)

    while True:
        try:
            line = input_func(_prompt(current, session.feedback))
        except (EOFError, KeyboardInterrupt):
            print(file=output)
            return 0

        try:
            command = _parse_interactive_command(line)
        except ValueError as exc:
            print(f"error: {exc}", file=output)
            continue

        if command is None:
            continue
        if command == "done":
            return 0
        if command == "help":
            print(_HELP_TEXT, end="", file=output)
            continue
        if command == "show":
            session = session.rerank()
            current = session.ranked_results
            print("Updated ranking from accumulated feedback:", file=output)
            _print_evidence(current, output=output, presentation_numbers=True)
            continue
        if command == "expand":
            try:
                refined_query = refiner.refine(
                    session.query,
                    session.candidates,
                    session.feedback,
                )
            except ValueError as exc:
                print(f"error: {exc}", file=output)
                continue

            print("Searching with refined query:", file=output)
            print(refined_query, file=output)
            try:
                new_evidence = fetch_func(refined_query, limit)
            except (EvidenceFetcherError, ValueError) as exc:
                print(f"error: expansion failed: {exc}", file=output)
                continue

            before_count = len(session.candidates)
            session = session.with_evidence(new_evidence).rerank()
            current = session.ranked_results
            added_count = len(session.candidates) - before_count
            print(f"Added {_result_count(added_count)}.", file=output)
            print("Updated ranking:", file=output)
            _print_evidence(current, output=output, presentation_numbers=True)
            continue

        if isinstance(command, str):
            raise AssertionError(f"unsupported interactive command: {command}")

        try:
            urls = _resolve_feedback_urls(command.positions, current)
        except ValueError as exc:
            print(f"error: {exc}", file=output)
            continue

        for url in urls:
            session = session.with_feedback(url, command.label)
        positions = " ".join(str(position) for position in command.positions)
        print(
            f"recorded {command.label.value}: {positions} "
            f"({_feedback_count(len(session.feedback))} total)",
            file=output,
        )


def _parse_interactive_command(
    line: str,
) -> _FeedbackCommand | str | None:
    parts = line.split()
    if not parts:
        return None

    raw_command = parts[0].casefold()
    command = _COMMAND_ALIASES.get(raw_command, raw_command)
    if command in {"done", "help", "show", "expand"}:
        if len(parts) > 1:
            raise ValueError(f"{raw_command} does not accept result numbers")
        return command

    label = _FEEDBACK_COMMANDS.get(raw_command)
    if label is None:
        raise ValueError(f"unknown command: {parts[0]}")
    if len(parts) == 1:
        raise ValueError(f"{raw_command} requires at least one result number")

    return _FeedbackCommand(label=label, positions=_parse_positions(parts[1:]))


def _parse_positions(values: Sequence[str]) -> tuple[int, ...]:
    positions: list[int] = []
    seen: set[int] = set()
    for value in values:
        try:
            position = int(value)
        except ValueError as exc:
            raise ValueError(f"not a result number: {value}") from exc
        if position < 1:
            raise ValueError(f"result number must be positive: {value}")
        if position in seen:
            continue
        seen.add(position)
        positions.append(position)
    return tuple(positions)


def _resolve_feedback_urls(
    positions: Sequence[int],
    displayed_results: Sequence[Evidence],
) -> tuple[str, ...]:
    urls: list[str] = []
    for position in positions:
        if position > len(displayed_results):
            raise ValueError(f"result number out of range: {position}")
        urls.append(displayed_results[position - 1].url)
    return tuple(urls)


def _print_evidence(
    evidence: Sequence[Evidence],
    *,
    output: TextIO,
    presentation_numbers: bool = False,
) -> None:
    for index, item in enumerate(evidence, start=1):
        rank = index if presentation_numbers else item.rank
        print(f"{rank if rank is not None else '-'}. {item.title}", file=output)
        print(f"   {item.url}", file=output)
        if item.snippet:
            print(f"   {item.snippet}", file=output)


def _fetch_evidence(query: str, limit: int) -> list[Evidence]:
    return fetch_evidence(query, limit=limit)


def _prompt(
    displayed_results: Sequence[Evidence],
    feedback: Sequence[object],
) -> str:
    return f"[{len(displayed_results)} results, {_feedback_count(len(feedback))}] > "


def _feedback_count(count: int) -> str:
    noun = "item" if count == 1 else "items"
    return f"{count} feedback {noun}"


def _result_count(count: int) -> str:
    return f"{count} new result" if count == 1 else f"{count} new results"
