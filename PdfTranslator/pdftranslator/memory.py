"""Chroma translation memory: glossary terms and previously translated segments."""

from __future__ import annotations

import csv
import hashlib
import io
import re
import threading
import time
import unicodedata

import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma

from pdftranslator.config import CHROMA_DIR, COLLECTION, GLOSSARY, MEMORY_DISTANCE
from pdftranslator.embeddings import get_embedder

_lock = threading.Lock()
_state = {"ready": False, "error": None}
_client: chromadb.ClientAPI | None = None
_store: Chroma | None = None


def is_ready() -> bool:
    return bool(_state["ready"])


def warmup_error() -> str | None:
    return _state["error"]


def warmup() -> None:
    """Download the embedding model if needed, open Chroma, load glossary.csv."""
    with _lock:
        if _state["ready"]:
            return
        try:
            get_embedder().embed_query("réunion")
            _vectorstore()
            seed_glossary()
        except Exception as exc:
            _state["error"] = str(exc)
            raise
        _state["error"] = None
        _state["ready"] = True


def seed_glossary(csv_text: str | None = None) -> int:
    """Store each glossary row both ways: French → Dutch and Dutch → French."""
    if csv_text is None:
        csv_text = GLOSSARY.read_text(encoding="utf-8-sig")
    rows = parse_glossary(csv_text)
    if not rows:
        raise ValueError("The glossary CSV needs columns french,dutch and at least one row.")
    _upsert_glossary(rows)
    return len(rows)


def parse_glossary(csv_text: str) -> list[tuple[str, str]]:
    """Read (french, dutch) pairs. `source,target` is accepted as an alias."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("The glossary CSV needs a header row.")
    fields = {(name or "").strip().lower() for name in reader.fieldnames}
    if "french" in fields and "dutch" in fields:
        french_key, dutch_key = "french", "dutch"
    elif "source" in fields and "target" in fields:
        french_key, dutch_key = "source", "target"
    else:
        raise ValueError("Use columns french,dutch.")

    rows: list[tuple[str, str]] = []
    for raw in reader:
        lowered = {(key or "").strip().lower(): (value or "").strip() for key, value in raw.items()}
        french = lowered.get(french_key, "")
        dutch = lowered.get(dutch_key, "")
        if not french or not dutch:
            continue
        if len(french) > 180 or len(dutch) > 180:
            continue
        rows.append((french, dutch))
    return rows


def exact(text: str, pair: str) -> str | None:
    """Return a saved translation when this exact segment was translated before."""
    found = _collection().get(ids=[_row_id("segment", pair, text)], include=["metadatas"])
    metas = found.get("metadatas") or []
    if not metas or metas[0] is None:
        return None
    if metas[0].get("kind") != "segment":
        return None
    target = metas[0].get("target")
    return str(target) if target else None


def hints(text: str, pair: str) -> list[dict]:
    """Glossary hits (the term appears in the segment) plus similar saved segments."""
    found = _glossary_hits(text, pair) + _similar_segments(text, pair)
    for item in found:
        item.pop("ord", None)
    return found


def remember(source: str, target: str, source_lang: str, target_lang: str) -> None:
    """Save one source → target pair so the next PDF can reuse it."""
    pair = f"{source_lang}-{target_lang}"
    _upsert(
        ids=[_row_id("segment", pair, source)],
        texts=[source],
        metas=[
            {
                "target": target,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "pair": pair,
                "kind": "segment",
                "added_at": int(time.time()),
                "ord": 0,
            }
        ],
    )


def clear_translations() -> int:
    """Delete saved segments. Glossary rows stay."""
    column = _collection()
    found = column.get(where={"kind": "segment"}, include=[])
    ids = found.get("ids") or []
    if ids:
        column.delete(ids=ids)
    return len(ids)


def summary() -> dict:
    """Glossary (French → Dutch rows) and the newest saved segments, for the side panel."""
    if not _state["ready"]:
        return {
            "ready": False,
            "glossary_count": 0,
            "segment_count": 0,
            "glossary": [],
            "recent": [],
        }
    rows = _rows()
    glossary = [row for row in rows if row["kind"] == "glossary" and row["pair"] == "fr-nl"]
    glossary.sort(key=lambda row: row["ord"])
    segments = [row for row in rows if row["kind"] == "segment"]
    segments.sort(key=lambda row: row["added_at"], reverse=True)
    return {
        "ready": True,
        "glossary_count": len(glossary),
        "segment_count": len(segments),
        "glossary": [{"source": row["source"], "target": row["target"]} for row in glossary],
        "recent": [
            {
                "source": _clip(row["source"], 160),
                "target": _clip(row["target"], 160),
                "pair": row["pair"],
            }
            for row in segments[:6]
        ],
    }


def _glossary_hits(text: str, pair: str) -> list[dict]:
    found = _collection().get(
        where={"$and": [{"kind": "glossary"}, {"pair": pair}]},
        include=["documents", "metadatas"],
    )
    hits = []
    for doc, meta in zip(found.get("documents") or [], found.get("metadatas") or []):
        if not doc or not meta:
            continue
        if _contains(text, doc):
            hits.append(
                {
                    "source": doc,
                    "target": meta["target"],
                    "via": "glossary",
                    "distance": None,
                    "ord": int(meta.get("ord", 0)),
                }
            )
    hits.sort(key=lambda hit: (-len(hit["source"]), hit["ord"]))
    return hits[:8]


def _similar_segments(text: str, pair: str) -> list[dict]:
    column = _collection()
    existing = column.get(
        where={"$and": [{"kind": "segment"}, {"pair": pair}]},
        include=[],
    )
    count = len(existing.get("ids") or [])
    if count == 0:
        return []
    matches = _vectorstore().similarity_search_with_score(
        text,
        k=min(3, count),
        filter={"$and": [{"kind": "segment"}, {"pair": pair}]},
    )
    hits = []
    own_id = _row_id("segment", pair, text)
    for doc, distance in matches:
        distance = float(distance)
        if distance > MEMORY_DISTANCE:
            continue
        if _row_id("segment", pair, doc.page_content) == own_id:
            continue
        target = str(doc.metadata.get("target") or "").strip()
        if not target:
            continue
        hits.append(
            {
                "source": _clip(doc.page_content, 220),
                "target": _clip(target, 400),
                "via": "memory",
                "distance": round(distance, 3),
            }
        )
    return hits[:2]


def _upsert_glossary(rows: list[tuple[str, str]]) -> None:
    texts: list[str] = []
    metas: list[dict] = []
    ids: list[str] = []
    now = int(time.time())
    for index, (french, dutch) in enumerate(rows):
        texts.append(french)
        metas.append(_glossary_meta(dutch, "fr", "nl", index, now))
        ids.append(_row_id("glossary", "fr-nl", french))
        texts.append(dutch)
        metas.append(_glossary_meta(french, "nl", "fr", index, now))
        ids.append(_row_id("glossary", "nl-fr", dutch))
    _upsert(ids, texts, metas)


def _glossary_meta(
    target: str,
    source_lang: str,
    target_lang: str,
    index: int,
    now: int,
) -> dict:
    return {
        "target": target,
        "source_lang": source_lang,
        "target_lang": target_lang,
        "pair": f"{source_lang}-{target_lang}",
        "kind": "glossary",
        "added_at": now,
        "ord": index,
    }


def _upsert(ids: list[str], texts: list[str], metas: list[dict]) -> None:
    vectors = get_embedder().embed_documents(texts)
    _collection().upsert(ids=ids, embeddings=vectors, documents=texts, metadatas=metas)


def _rows() -> list[dict]:
    found = _collection().get(include=["documents", "metadatas"])
    rows = []
    for doc, meta in zip(found.get("documents") or [], found.get("metadatas") or []):
        if not doc or not meta:
            continue
        rows.append(
            {
                "source": doc,
                "target": str(meta.get("target") or ""),
                "kind": str(meta.get("kind") or ""),
                "pair": str(meta.get("pair") or ""),
                "added_at": int(meta.get("added_at") or 0),
                "ord": int(meta.get("ord") or 0),
            }
        )
    return rows


def _vectorstore() -> Chroma:
    global _store
    if _store is None:
        _store = Chroma(
            client=_chroma(),
            collection_name=COLLECTION,
            embedding_function=get_embedder(),
            collection_metadata={"hnsw:space": "cosine"},
        )
    return _store


def _collection():
    return _vectorstore()._collection


def _chroma() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def _row_id(kind: str, pair: str, text: str) -> str:
    normalized = " ".join(text.casefold().split())
    return hashlib.sha1(f"{kind}|{pair}|{normalized}".encode("utf-8")).hexdigest()


def _contains(text: str, term: str) -> bool:
    """True when the glossary term appears as a whole word, accents ignored."""
    needle = _fold(term).strip()
    if len(needle) < 4:
        return False
    return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", _fold(text)) is not None


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.casefold())
    return "".join(char for char in text if unicodedata.category(char) != "Mn")


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"
