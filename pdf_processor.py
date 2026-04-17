"""
pdf_processor.py – Extract and chunk text from an uploaded PDF.
"""
from __future__ import annotations
from typing import List
from pypdf import PdfReader


CHUNK_SIZE    = 800   # characters per chunk
CHUNK_OVERLAP = 150   # overlap between chunks to preserve context


def extract_text(filepath: str) -> str:
    """Extract all text from a PDF file."""
    reader = PdfReader(filepath)
    pages_text = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages_text.append(text.strip())
    return "\n\n".join(pages_text)


def chunk_text(text: str) -> List[str]:
    """Split text into overlapping chunks for embedding."""
    chunks: List[str] = []
    start = 0
    text = text.strip()
    while start < len(text):
        end = start + CHUNK_SIZE
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def process_pdf(filepath: str) -> List[str]:
    """Full pipeline: extract text → chunk → return chunks."""
    raw_text = extract_text(filepath)
    if not raw_text:
        raise ValueError("No extractable text found in PDF.")
    chunks = chunk_text(raw_text)
    return chunks
