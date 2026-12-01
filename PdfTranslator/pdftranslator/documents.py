"""PDF → pages → segments. LangChain splits; overlap is 0."""

from __future__ import annotations

import re
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from pdftranslator.config import CHUNK_OVERLAP, CHUNK_SIZE


def clean_page(text: str) -> str:
    """Join visual line wraps, keep blank lines between paragraphs."""
    text = text.replace("\x00", "").replace("\f", "\n")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def load_pages(path: Path) -> list[dict]:
    """One dict per page that has text. Page numbers start at 1.

    PyPDFLoader's `page` metadata is 0-based.
    """
    docs = PyPDFLoader(str(path)).load()
    pages = []
    for doc in docs:
        text = clean_page(doc.page_content or "")
        if not text:
            continue
        pages.append({"page": int(doc.metadata.get("page", 0)) + 1, "text": text})
    return pages


def split_pages(pages: list[dict]) -> list[dict]:
    """Split each page on paragraph breaks. Chunks never share characters."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " "],
    )
    docs = [
        Document(page_content=page["text"], metadata={"page": page["page"]})
        for page in pages
    ]
    segments = []
    for chunk in splitter.split_documents(docs):
        text = chunk.page_content.strip()
        if text:
            segments.append({"page": int(chunk.metadata["page"]), "text": text})
    return segments
