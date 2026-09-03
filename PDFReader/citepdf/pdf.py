"""PDF -> pages -> overlapping chunks. Citations stay honest: one page per chunk."""

from pathlib import Path

from pypdf import PdfReader

from citepdf.config import CHUNK_OVERLAP, CHUNK_SIZE


def extract_pages(pdf_path: Path) -> list[dict]:
    """Turn a PDF into [{page, text}, ...]. Page numbers start at 1 for citations."""
    reader = PdfReader(str(pdf_path))
    pages = []
    for index, page in enumerate(reader.pages, start=1):
        text = " ".join((page.extract_text() or "").split())
        if text:
            pages.append({"page": index, "text": text})
    if not pages:
        raise ValueError("No extractable text. This app needs a text PDF, not a scan.")
    return pages


def chunk_pages(
    pages: list[dict],
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[dict]:
    """Split each page into overlapping windows. Chunks never cross a page."""
    chunks = []
    for page in pages:
        text = page["text"]
        start = 0
        n = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            piece = text[start:end]
            if end < len(text):
                cut = piece.rfind(" ")
                if cut > chunk_size // 2:
                    end = start + cut
                    piece = text[start:end]
            piece = piece.strip()
            if piece:
                chunks.append({"page": page["page"], "chunk": n, "text": piece})
                n += 1
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks
