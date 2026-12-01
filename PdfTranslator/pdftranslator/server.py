"""HTTP API and the browser UI. Translation itself lives in pipeline.py."""

from __future__ import annotations

import json
import re
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from pdftranslator.config import (
    OUT_DIR,
    ROOT,
    SAMPLE_FR,
    SAMPLE_NL,
    UPLOAD_DIR,
    gemini_api_key,
    gemini_model,
)
from pdftranslator import memory
from pdftranslator.pipeline import translate_pdf
from pdftranslator.sample_pdf import write_samples


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the embedding model in the background so the page can show progress."""
    threading.Thread(target=_warm, daemon=True).start()
    yield


def _warm() -> None:
    try:
        memory.warmup()
    except Exception:
        # warmup() stores the message; /api/health reads it.
        return


app = FastAPI(title="PdfTranslator", version="1.0.0", lifespan=lifespan)


def _require_ready() -> None:
    if memory.is_ready():
        return
    detail = memory.warmup_error() or "The embedding model is still loading."
    raise HTTPException(status_code=503, detail=detail)


@app.get("/api/health")
def health():
    """Model status, Gemini key, and how much memory is stored."""
    counts = memory.summary()
    return {
        "ready": memory.is_ready(),
        "error": memory.warmup_error(),
        "llm": bool(gemini_api_key()),
        "model": gemini_model() if gemini_api_key() else None,
        "glossary": counts["glossary_count"],
        "segments": counts["segment_count"],
    }


@app.get("/api/memory")
def memory_view():
    """Glossary terms and the newest saved segments for the side panel."""
    return memory.summary()


@app.post("/api/memory/reset")
def reset_memory():
    """Delete saved translations. Glossary terms are loaded again from glossary.csv."""
    _require_ready()
    removed = memory.clear_translations()
    return {"removed": removed, **memory.summary()}


@app.post("/api/glossary")
async def upload_glossary(file: UploadFile = File(...)):
    """Upsert a CSV (columns french,dutch) into Chroma, both directions."""
    _require_ready()
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Upload a CSV with columns french,dutch.")
    try:
        text = (await file.read()).decode("utf-8-sig")
        count = memory.seed_glossary(text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"terms": count, **memory.summary()}


@app.post("/api/translate")
async def translate(file: UploadFile = File(...), direction: str = Form("auto")):
    """Save an uploaded PDF, translate it, and return both texts plus a download id."""
    _require_ready()
    _check_direction(direction)
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Upload a PDF.")
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="That file is empty.")
    if len(raw) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="PDF is larger than 15 MB.")
    saved = UPLOAD_DIR / f"{uuid.uuid4().hex}.pdf"
    saved.write_bytes(raw)
    try:
        return _run(saved, direction, Path(file.filename).name)
    finally:
        saved.unlink(missing_ok=True)


@app.post("/api/translate/sample")
def translate_sample(direction: str = Form("auto")):
    """Translate the bundled French note, or the Dutch note when direction is nl-fr."""
    _require_ready()
    _check_direction(direction)
    write_samples()
    path = SAMPLE_NL if direction == "nl-fr" else SAMPLE_FR
    return _run(path, direction, path.name)


@app.get("/api/download/{job_id}")
def download(job_id: str):
    """Return the translated PDF for a job id from the last response."""
    if not re.fullmatch(r"[a-f0-9]{10}", job_id):
        raise HTTPException(status_code=404, detail="That translation is gone. Run it again.")
    pdf_path = OUT_DIR / f"{job_id}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="That translation is gone. Run it again.")
    name = "translation.pdf"
    meta_path = OUT_DIR / f"{job_id}.json"
    if meta_path.exists():
        name = json.loads(meta_path.read_text(encoding="utf-8")).get("download_name", name)
    return FileResponse(pdf_path, filename=name, media_type="application/pdf")


def _run(path: Path, direction: str, filename: str) -> dict:
    try:
        return translate_pdf(path, direction, filename=filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def _check_direction(direction: str) -> None:
    if direction not in {"auto", "fr-nl", "nl-fr"}:
        raise HTTPException(status_code=400, detail="Direction must be auto, fr-nl, or nl-fr.")


app.mount("/", StaticFiles(directory=str(ROOT / "static"), html=True), name="ui")
