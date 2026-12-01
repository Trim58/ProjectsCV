"""Paths, limits, and the Gemini key. Imported by every other module."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)

DATA_DIR = ROOT / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
CHROMA_DIR = DATA_DIR / "chroma"
OUT_DIR = DATA_DIR / "out"
MODEL_DIR = DATA_DIR / "models"

for folder in (UPLOAD_DIR, CHROMA_DIR, OUT_DIR, MODEL_DIR):
    folder.mkdir(parents=True, exist_ok=True)

FONT = ROOT / "fonts" / "DejaVuSans.ttf"
FONT_BOLD = ROOT / "fonts" / "DejaVuSans-Bold.ttf"
GLOSSARY = ROOT / "glossary.csv"
SAMPLE_FR = ROOT / "sample_fr.pdf"
SAMPLE_NL = ROOT / "sample_nl.pdf"

COLLECTION = "translation_memory"
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# Characters, not tokens. Overlap stays 0: a repeated sentence would be
# translated twice and written twice into the new PDF.
CHUNK_SIZE = 320
CHUNK_OVERLAP = 0
BATCH_SIZE = 5
MAX_PAGES = 25
MAX_SEGMENTS = 100
# Chroma cosine distance. Smaller is closer. Above this, a saved segment is ignored.
MEMORY_DISTANCE = 0.40

HOST = "127.0.0.1"
PORT = 8091

LANG_NAMES = {"fr": "French", "nl": "Dutch"}


def gemini_api_key() -> str:
    """Read the key on every call so an edited .env is picked up without a code change."""
    load_dotenv(ROOT / ".env", override=True)
    return os.getenv("GEMINI_API_KEY", "").strip()


def gemini_model() -> str:
    load_dotenv(ROOT / ".env", override=True)
    return os.getenv("GEMINI_MODEL", "gemini-3.6-flash").strip() or "gemini-3.6-flash"
