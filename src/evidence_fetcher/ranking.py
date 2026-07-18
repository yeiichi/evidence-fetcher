"""Local relevance ranking for normalized evidence results."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import replace
from typing import Protocol

from evidence_fetcher.models import Evidence

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")


class EvidenceRanker(Protocol):
    """Rank normalized evidence independently from provider retrieval."""

    def rank(self, query: str, evidence: Sequence[Evidence]) -> list[Evidence]:
        """Return evidence ordered by local relevance to the query."""


class TfidfEvidenceRanker:
    """Small standard-library TF-IDF ranker for title and snippet text."""

    def rank(self, query: str, evidence: Sequence[Evidence]) -> list[Evidence]:
        query_terms = _tokenize(query)
        if not evidence:
            return []
        if not query_terms:
            return _with_ranks(evidence)

        documents = [_tokenize(_document_text(item)) for item in evidence]
        idf = _inverse_document_frequency(documents)
        query_counts = Counter(query_terms)

        scored = [
            (
                _score_document(query_counts, Counter(document), idf),
                index,
                item,
            )
            for index, (item, document) in enumerate(
                zip(evidence, documents, strict=True)
            )
        ]
        scored.sort(key=lambda scored_item: (-scored_item[0], scored_item[1]))
        return _with_ranks([item for _, _, item in scored])


def _document_text(evidence: Evidence) -> str:
    return f"{evidence.title} {evidence.title} {evidence.snippet}"


def _tokenize(text: str) -> list[str]:
    return [match.group(0).casefold() for match in _TOKEN_RE.finditer(text)]


def _inverse_document_frequency(documents: Sequence[Sequence[str]]) -> dict[str, float]:
    document_count = len(documents)
    document_frequency: Counter[str] = Counter()
    for document in documents:
        document_frequency.update(set(document))

    return {
        term: math.log((1 + document_count) / (1 + frequency)) + 1
        for term, frequency in document_frequency.items()
    }


def _score_document(
    query_counts: Counter[str],
    document_counts: Counter[str],
    idf: dict[str, float],
) -> float:
    if not document_counts:
        return 0.0

    document_length = sum(document_counts.values())
    score = 0.0
    for term, query_count in query_counts.items():
        term_frequency = document_counts[term] / document_length
        score += query_count * term_frequency * idf.get(term, 0.0)
    return score


def _with_ranks(evidence: Sequence[Evidence]) -> list[Evidence]:
    return [replace(item, rank=index) for index, item in enumerate(evidence, start=1)]
