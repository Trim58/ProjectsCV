"""Persist MiniLM embeddings in Chroma. Same model for chunks and questions."""

from __future__ import annotations

from chromadb import PersistentClient
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

from citepdf.config import CHROMA_DIR

COLLECTION = "pdf_chunks"
_embed = DefaultEmbeddingFunction()


def _collection():
    """Open the on-disk Chroma table (create it if missing). MiniLM is attached here."""
    client = PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(
        name=COLLECTION,
        embedding_function=_embed,
        metadata={"hnsw:space": "cosine"},
    )


def add_document(doc_id: str, filename: str, chunks: list[dict]) -> int:
    """Embed chunk texts with MiniLM and save them, plus page/filename metadata."""
    if not chunks:
        return 0
    _collection().add(
        ids=[f"{doc_id}:p{c['page']}-c{c['chunk']}" for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[
            {
                "doc_id": doc_id,
                "filename": filename,
                "page": c["page"],
                "chunk": c["chunk"],
            }
            for c in chunks
        ],
    )
    return len(chunks)


def list_documents() -> list[dict]:
    """Group stored chunks by PDF so the UI can list filenames and chunk counts."""
    result = _collection().get(include=["metadatas"])
    metas = result.get("metadatas") or []
    if not metas:
        return []
    seen: dict[str, dict] = {}
    for meta in result["metadatas"]:
        doc_id = meta["doc_id"]
        if doc_id not in seen:
            seen[doc_id] = {"id": doc_id, "filename": meta["filename"], "chunks": 0}
        seen[doc_id]["chunks"] += 1
    return list(seen.values())


def query(question: str, top_k: int) -> list[dict]:
    """Embed the question with the same MiniLM and return the nearest chunks."""
    collection = _collection()
    if collection.count() == 0:
        return []
    result = collection.query(
        query_texts=[question],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )
    hits = []
    for text, meta, distance in zip(
        result["documents"][0],
        result["metadatas"][0],
        result["distances"][0],
    ):
        hits.append(
            {
                "text": text,
                "page": int(meta["page"]),
                "chunk": int(meta["chunk"]),
                "filename": meta["filename"],
                "distance": float(distance),
            }
        )
    return hits


def reset() -> None:
    """Delete all vectors and recreate an empty collection."""
    client = PersistentClient(path=str(CHROMA_DIR))
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    _collection()
