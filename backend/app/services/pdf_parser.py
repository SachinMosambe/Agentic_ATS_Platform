"""Utility service for extracting and normalising raw text from PDF files."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

import pdfplumber


def extract_text_from_pdf(path: str) -> str:
    """
    Extract all text from a PDF file and apply light normalisation.

    - Primary extractor: pdfplumber
    - Fallback: pymupdf (fitz) when pdfplumber yields empty text
    - Post-processing:
        - strip leading/trailing whitespace
        - collapse excessive blank lines
        - deduplicate consecutive identical lines
    """
    raw = _extract_pdfplumber(path)
    if not raw.strip():
        raw = _extract_pymupdf(path)

    return _normalise_text(raw)


def _extract_pdfplumber(path: str) -> str:
    try:
        with pdfplumber.open(path) as pdf:
            pages: List[str] = []
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    pages.append(page_text)
            return "\n".join(pages)
    except Exception:
        return ""


def _extract_pymupdf(path: str) -> str:
    try:
        import fitz  # pymupdf

        doc = fitz.open(path)
        pages = [page.get_text() for page in doc]
        doc.close()
        return "\n".join(pages)
    except Exception:
        return ""


def _normalise_text(text: str) -> str:
    """Apply simple cleanup to make downstream parsing and embedding more robust."""
    if not text:
        return ""

    lines = [ln.rstrip() for ln in text.splitlines()]

    normalised: List[str] = []
    last_nonempty: str | None = None

    for ln in lines:
        stripped = ln.strip()

        # Collapse runs of empty lines
        if not stripped:
            if normalised and normalised[-1] != "":
                normalised.append("")
            continue

        # Deduplicate consecutive identical content lines
        if last_nonempty is not None and stripped == last_nonempty:
            continue

        normalised.append(stripped)
        last_nonempty = stripped

    # Remove leading/trailing blank lines introduced by normalisation
    while normalised and normalised[0] == "":
        normalised.pop(0)
    while normalised and normalised[-1] == "":
        normalised.pop()

    return "\n".join(normalised)

