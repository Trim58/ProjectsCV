"""Extract, search the memory, translate what is new, write the PDF."""

from __future__ import annotations

import json
import re
import uuid
from collections import defaultdict
from pathlib import Path

from pdftranslator.config import (
    LANG_NAMES,
    MAX_PAGES,
    MAX_SEGMENTS,
    OUT_DIR,
    gemini_api_key,
)
from pdftranslator.documents import load_pages, split_pages
from pdftranslator.languages import resolve_direction
from pdftranslator import memory
from pdftranslator.render import render_pdf


def translate_pdf(path: Path, direction: str, filename: str | None = None) -> dict:
    """Run one PDF end to end and return the payload the UI renders."""
    filename = filename or path.name
    pages = load_pages(path)
    if not pages:
        raise ValueError("No extractable text. Scanned PDFs are not supported.")
    if len(pages) > MAX_PAGES:
        raise ValueError(f"This PDF has {len(pages)} pages. The limit is {MAX_PAGES}.")

    segments = split_pages(pages)
    if not segments:
        raise ValueError("No extractable text. Scanned PDFs are not supported.")
    if len(segments) > MAX_SEGMENTS:
        raise ValueError(
            f"This PDF split into {len(segments)} segments. The limit is {MAX_SEGMENTS}."
        )

    sample = "\n\n".join(segment["text"] for segment in segments[:8])
    source_lang, target_lang, warning = resolve_direction(sample, direction)
    pair = f"{source_lang}-{target_lang}"

    pending: list[int] = []
    for index, segment in enumerate(segments):
        saved = memory.exact(segment["text"], pair)
        if saved is not None:
            segment["translation"] = saved
            segment["reused"] = True
            segment["hints"] = []
            continue
        segment["reused"] = False
        segment["hints"] = memory.hints(segment["text"], pair)
        segment["translation"] = None
        pending.append(index)

    model_calls = 0
    if pending:
        if not gemini_api_key():
            raise RuntimeError("Set GEMINI_API_KEY in .env")
        translated, model_calls = memory_translate(pending, segments, source_lang, target_lang)
        for index, text in zip(pending, translated):
            segments[index]["translation"] = text
            memory.remember(segments[index]["text"], text, source_lang, target_lang)

    grouped: dict[int, list[dict]] = defaultdict(list)
    for segment in segments:
        grouped[segment["page"]].append(segment)

    page_rows = []
    for page in pages:
        parts = grouped.get(page["page"], [])
        page_rows.append(
            {
                "page": page["page"],
                "source": "\n\n".join(part["text"] for part in parts),
                "target": "\n\n".join(part["translation"] or "" for part in parts),
            }
        )

    job_id = uuid.uuid4().hex[:10]
    pdf_path = OUT_DIR / f"{job_id}.pdf"
    render_pdf(pdf_path, page_rows, filename, source_lang, target_lang)
    download_name = f"{_stem(filename)}.{target_lang}.pdf"
    (OUT_DIR / f"{job_id}.json").write_text(
        json.dumps({"download_name": download_name}),
        encoding="utf-8",
    )

    unique_hints = _unique_hints(segments)
    return {
        "job_id": job_id,
        "filename": filename,
        "source_lang": source_lang,
        "target_lang": target_lang,
        "direction_label": f"{LANG_NAMES[source_lang]} → {LANG_NAMES[target_lang]}",
        "warning": warning,
        "download": f"/api/download/{job_id}",
        "download_name": download_name,
        "pages": page_rows,
        "segments": [
            {
                "page": segment["page"],
                "text": segment["text"],
                "translation": segment["translation"],
                "reused": segment["reused"],
            }
            for segment in segments
        ],
        "hints": unique_hints,
        "stats": {
            "pages": len(page_rows),
            "segments": len(segments),
            "reused": sum(1 for segment in segments if segment["reused"]),
            "translated": len(pending),
            "glossary_hits": sum(1 for hint in unique_hints if hint["via"] == "glossary"),
            "memory_hits": sum(1 for hint in unique_hints if hint["via"] == "memory"),
            "model_calls": model_calls,
        },
    }


def memory_translate(pending, segments, source_lang: str, target_lang: str):
    """Local import so a missing Gemini package fails only when a call is required."""
    from pdftranslator.translate import translate_segments

    items = [
        {"text": segments[index]["text"], "hints": segments[index]["hints"]}
        for index in pending
    ]
    return translate_segments(items, source_lang, target_lang)


def _unique_hints(segments: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for segment in segments:
        for hint in segment.get("hints") or []:
            key = (hint["via"], hint["source"], hint["target"])
            if key in seen:
                continue
            seen.add(key)
            unique.append(
                {
                    "source": hint["source"],
                    "target": hint["target"],
                    "via": hint["via"],
                    "distance": hint.get("distance"),
                }
            )
    return unique


def _stem(filename: str) -> str:
    stem = Path(filename).stem
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._") or "document"
    return stem[:80]
