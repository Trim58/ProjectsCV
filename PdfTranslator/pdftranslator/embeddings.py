"""One embedding model for French and Dutch. Chroma searches with it."""

from __future__ import annotations

from langchain_core.embeddings import Embeddings

from pdftranslator.config import EMBED_MODEL, MODEL_DIR

_embedder: Embeddings | None = None


class MultilingualEmbeddings(Embeddings):
    """paraphrase-multilingual-MiniLM-L12-v2, 384 dimensions, local ONNX weights."""

    def __init__(self) -> None:
        from fastembed import TextEmbedding

        self._model = TextEmbedding(model_name=EMBED_MODEL, cache_dir=str(MODEL_DIR))

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return [vector.tolist() for vector in self._model.embed(list(texts))]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


def get_embedder() -> Embeddings:
    """Load the model once. The first call downloads the weights into data/models."""
    global _embedder
    if _embedder is None:
        _embedder = MultilingualEmbeddings()
    return _embedder
