from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
import re

from backend.docqa.chunking import TextChunk


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: TextChunk
    score: float


class TfidfRetriever:
    def __init__(self, chunks: list[TextChunk]) -> None:
        if not chunks:
            raise ValueError("No text could be extracted from this PDF.")
        self.chunks = chunks
        self.documents = [_tokenize(chunk.text) for chunk in chunks]
        self.idf = _inverse_document_frequency(self.documents)
        self.vectors = [_tfidf_vector(tokens, self.idf) for tokens in self.documents]

    def search(self, question: str, top_k: int = 4) -> list[RetrievedChunk]:
        query_vector = _tfidf_vector(_tokenize(question), self.idf)
        scored = [
            (index, _cosine_similarity(query_vector, vector))
            for index, vector in enumerate(self.vectors)
        ]
        scored.sort(key=lambda row: row[1], reverse=True)

        return [
            RetrievedChunk(chunk=self.chunks[index], score=score)
            for index, score in scored[:top_k]
            if score > 0
        ]


def _tokenize(text: str) -> list[str]:
    return [
        token
        for token in re.findall(r"[a-zA-Z0-9]+", text.lower())
        if len(token) > 2 and token not in _STOP_WORDS
    ]


def _inverse_document_frequency(documents: list[list[str]]) -> dict[str, float]:
    doc_count = len(documents)
    document_frequency: Counter[str] = Counter()
    for tokens in documents:
        document_frequency.update(set(tokens))

    return {
        token: math.log((1 + doc_count) / (1 + frequency)) + 1
        for token, frequency in document_frequency.items()
    }


def _tfidf_vector(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    counts = Counter(tokens)
    total = sum(counts.values()) or 1
    return {
        token: (count / total) * idf[token]
        for token, count in counts.items()
        if token in idf
    }


def _cosine_similarity(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    dot_product = sum(value * right.get(token, 0.0) for token, value in left.items())
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot_product / (left_norm * right_norm)


_STOP_WORDS = {
    "the",
    "and",
    "for",
    "are",
    "but",
    "not",
    "you",
    "your",
    "with",
    "from",
    "that",
    "this",
    "was",
    "were",
    "will",
    "have",
    "has",
    "had",
    "who",
    "what",
    "when",
    "where",
    "why",
    "how",
    "which",
    "whose",
    "whom",
}

