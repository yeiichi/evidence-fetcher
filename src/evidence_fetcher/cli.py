"""Command-line interface for evidence-fetcher."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from evidence_fetcher import fetch_evidence
from evidence_fetcher.exceptions import EvidenceFetcherError


def main(argv: Sequence[str] | None = None) -> int:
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
    args = parser.parse_args(argv)

    try:
        evidence = fetch_evidence(args.query, limit=args.limit)
    except (EvidenceFetcherError, ValueError) as exc:
        print(f"evidence-fetcher: {exc}", file=sys.stderr)
        return 1

    if args.format == "json":
        print(json.dumps([item.to_dict() for item in evidence], indent=2))
    else:
        for item in evidence:
            rank = item.rank if item.rank is not None else "-"
            print(f"{rank}. {item.title}")
            print(f"   {item.url}")
            if item.snippet:
                print(f"   {item.snippet}")

    return 0
