from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class TextChunk:
    text: str
    page: int
    chunk_id: int


def normalize_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_into_sentences(text: str) -> list[str]:
    text = normalize_text(text)
    if not text:
        return []
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def chunk_pages(
    pages: list[tuple[int, str]],
    max_words: int = 180,
    overlap_words: int = 35,
) -> list[TextChunk]:
    """Split page text into overlapping word chunks while preserving page numbers."""
    chunks: list[TextChunk] = []
    chunk_id = 0

    for page_number, page_text in pages:
        words = normalize_text(page_text).split()
        if not words:
            continue

        start = 0
        step = max(1, max_words - overlap_words)
        while start < len(words):
            end = min(start + max_words, len(words))
            text = " ".join(words[start:end])
            chunks.append(TextChunk(text=text, page=page_number, chunk_id=chunk_id))
            chunk_id += 1
            if end == len(words):
                break
            start += step

    return chunks

