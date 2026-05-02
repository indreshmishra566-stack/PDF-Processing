from __future__ import annotations

import re

from backend.docqa.chunking import split_into_sentences
from backend.docqa.retrieval import RetrievedChunk


QUESTION_WORDS = {
    "what",
    "when",
    "where",
    "who",
    "whom",
    "whose",
    "which",
    "why",
    "how",
    "is",
    "are",
    "was",
    "were",
    "do",
    "does",
    "did",
    "the",
    "a",
    "an",
    "of",
    "to",
    "in",
    "for",
    "and",
    "or",
}


def _question_terms(question: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9]+", question.lower())
    return {word for word in words if len(word) > 2 and word not in QUESTION_WORDS}


def build_answer(question: str, retrieved: list[RetrievedChunk]) -> tuple[str, list[int]]:
    """Create an extractive answer from retrieved document chunks only."""
    if not retrieved:
        return (
            "I could not find enough information in the uploaded document to answer that.",
            [],
        )

    candidates: list[tuple[str, int]] = []
    for item in retrieved:
        for sentence in split_into_sentences(item.chunk.text):
            candidates.append((sentence, item.chunk.page))

    if not candidates:
        return retrieved[0].chunk.text, [retrieved[0].chunk.page]

    terms = _question_terms(question)

    ranked: list[tuple[float, str, int]] = []
    for sentence, page in candidates:
        sentence_terms = set(re.findall(r"[a-zA-Z0-9]+", sentence.lower()))
        if not terms:
            score = 0.0
        else:
            overlap = terms & sentence_terms
            score = len(overlap) / len(terms)
        ranked.append((score, sentence, page))

    ranked.sort(key=lambda row: row[0], reverse=True)
    selected = [(sentence, page) for score, sentence, page in ranked[:3] if score > 0]

    if not selected:
        return (
            "I could not find enough information in the uploaded document to answer that.",
            [],
        )

    answer = " ".join(sentence for sentence, _ in selected)
    pages = sorted({page for _, page in selected})
    return answer, pages

