from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader


def load_pdf_pages(path: str | Path) -> list[tuple[int, str]]:
    """Return extracted text as (1-based page number, text) tuples."""
    reader = PdfReader(str(path))
    pages: list[tuple[int, str]] = []

    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append((index, text))

    return pages

