"""Retrieve, drop weak matches, then generate. This is the RAG loop."""

from __future__ import annotations

from citepdf.config import MAX_DISTANCE, TOP_K
from citepdf import llm, store

REFUSAL = (
    "I could not find this in the uploaded PDF. "
    "Try rephrasing, or upload a document that contains it."
)


def ask(question: str) -> dict:
    """Search, drop weak matches, then generate — or refuse without calling Gemini."""
    hits = store.query(question, TOP_K)
    grounded = [h for h in hits if h["distance"] <= MAX_DISTANCE]

    if not grounded:
        return {
            "answer": REFUSAL,
            "sources": [],
            "retrieved": hits,
            "grounded": False,
        }

    return {
        "answer": llm.generate(question, grounded),
        "sources": _sources(grounded),
        "retrieved": grounded,
        "grounded": True,
    }


def _sources(hits: list[dict]) -> list[dict]:
    """Unique filename+page cards for the UI (one row per page, not per chunk)."""
    seen = set()
    out = []
    for hit in hits:
        key = (hit["filename"], hit["page"])
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "filename": hit["filename"],
                "page": hit["page"],
                "snippet": hit["text"][:220],
                "distance": round(hit["distance"], 3),
            }
        )
    return out
