"""HTTP API + UI. RAG logic stays in rag.py."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from citepdf.config import ROOT, SAMPLE_PDF, UPLOAD_DIR
from citepdf import llm, store
from citepdf.pdf import chunk_pages, extract_pages
from citepdf.rag import ask

app = FastAPI(title="CitePDF", version="1.0.0")


class Question(BaseModel):
    """JSON body for POST /api/ask."""
    question: str = Field(min_length=2, max_length=2000)


@app.get("/api/health")
def health():
    """Status for the UI: Gemini key present, how many docs/chunks are indexed."""
    docs = store.list_documents()
    return {
        "llm": llm.llm_ready(),
        "model": "gemini" if llm.llm_ready() else None,
        "documents": len(docs),
        "chunks": sum(d["chunks"] for d in docs),
    }


@app.get("/api/documents")
def documents():
    """List indexed PDFs for the sidebar."""
    return {"documents": store.list_documents()}


@app.post("/api/reset")
def reset():
    """Wipe Chroma and delete uploaded files."""
    store.reset()
    for path in UPLOAD_DIR.glob("*"):
        if path.is_file():
            path.unlink()
    return {"ok": True}


def _index_pdf(saved: Path, filename: str) -> dict:
    """Extract → chunk → store. Shared by upload and Load sample."""
    pages = extract_pages(saved)
    chunks = chunk_pages(pages)
    doc_id = uuid.uuid4().hex[:10]
    stored = store.add_document(doc_id, filename, chunks)
    return {"id": doc_id, "filename": filename, "pages": len(pages), "chunks": stored}


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    """Save an uploaded PDF and index it."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Upload a PDF.")
    saved = UPLOAD_DIR / f"{uuid.uuid4().hex[:10]}.pdf"
    saved.write_bytes(await file.read())
    try:
        return _index_pdf(saved, Path(file.filename).name)
    except ValueError as error:
        saved.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/sample")
def load_sample():
    """Index sample.pdf (the Northwind demo)."""
    if not SAMPLE_PDF.exists():
        raise HTTPException(status_code=404, detail="sample.pdf missing. Run: python -m citepdf sample")
    return _index_pdf(SAMPLE_PDF, SAMPLE_PDF.name)


@app.post("/api/ask")
def ask_route(body: Question):
    """Run RAG and return answer + sources as JSON."""
    if not store.list_documents():
        raise HTTPException(status_code=400, detail="Upload a PDF first.")
    if not llm.llm_ready():
        raise HTTPException(status_code=503, detail="Set GEMINI_API_KEY in .env")
    return ask(body.question)


app.mount("/", StaticFiles(directory=str(ROOT / "static"), html=True), name="ui")
