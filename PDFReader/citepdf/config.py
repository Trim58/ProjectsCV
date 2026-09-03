from pathlib import Path

from dotenv import load_dotenv
import os

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)

DATA_DIR = ROOT / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
CHROMA_DIR = DATA_DIR / "chroma"
SAMPLE_PDF = ROOT / "sample.pdf"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 500
CHUNK_OVERLAP = 80
TOP_K = 3
MAX_DISTANCE = 0.75

def gemini_api_key() -> str:
    """Read the key from .env on every call (so a restart/reload picks up edits)."""
    load_dotenv(ROOT / ".env", override=True)
    return os.getenv("GEMINI_API_KEY", "").strip()


def gemini_model() -> str:
    load_dotenv(ROOT / ".env", override=True)
    return os.getenv("GEMINI_MODEL", "gemini-3.6-flash")


GEMINI_API_KEY = gemini_api_key()
GEMINI_MODEL = gemini_model()

SYSTEM_RULES = (
    "You answer ONLY from the PDF excerpts below. "
    "If the excerpts do not contain the answer, say you cannot find it in the PDF. "
    "Cite the page like [p.2]. Do not use outside knowledge."
)
