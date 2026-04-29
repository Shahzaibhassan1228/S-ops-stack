"""FAISS-backed vector memory for conversation and project context."""

from __future__ import annotations

import logging
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

logger = logging.getLogger("jarvis.memory")


class VectorMemory:
    """Embeds text with sentence-transformers and stores vectors in a FAISS index."""

    def __init__(self, index_path: str, model_name: str = "all-MiniLM-L6-v2") -> None:
        self._index_path = Path(index_path)
        self._index_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info("Loading embedding model '%s' …", model_name)
        self._model = SentenceTransformer(model_name)
        self._dim = self._model.get_sentence_embedding_dimension()

        self._texts: list[str] = []
        self._index: faiss.IndexFlatL2 = self._load_or_create()
        logger.info(
            "VectorMemory ready – %d vectors, dim=%d", self._index.ntotal, self._dim
        )

    # ── Public API ──

    def add(self, text: str) -> None:
        """Add a text entry to the vector store."""
        vec = self._embed(text)
        self._index.add(vec)
        self._texts.append(text)

    def search(self, query: str, top_k: int = 5) -> list[str]:
        """Return the *top_k* most similar texts."""
        if self._index.ntotal == 0:
            return []
        vec = self._embed(query)
        k = min(top_k, self._index.ntotal)
        _, indices = self._index.search(vec, k)
        results: list[str] = []
        for idx in indices[0]:
            if 0 <= idx < len(self._texts):
                results.append(self._texts[idx])
        return results

    def save(self) -> None:
        """Persist the index and texts to disk."""
        faiss.write_index(self._index, str(self._index_path))
        texts_path = self._index_path.with_suffix(".texts.txt")
        texts_path.write_text("\n<SEP>\n".join(self._texts), encoding="utf-8")
        logger.info("Saved %d vectors to %s", self._index.ntotal, self._index_path)

    def clear(self) -> None:
        """Reset the vector store."""
        self._index = faiss.IndexFlatL2(self._dim)
        self._texts.clear()

    # ── Internal ──

    def _embed(self, text: str) -> np.ndarray:
        vec = self._model.encode([text], convert_to_numpy=True)
        return np.array(vec, dtype=np.float32)

    def _load_or_create(self) -> faiss.IndexFlatL2:
        if self._index_path.exists():
            logger.info("Loading existing FAISS index from %s", self._index_path)
            index = faiss.read_index(str(self._index_path))
            texts_path = self._index_path.with_suffix(".texts.txt")
            if texts_path.exists():
                raw = texts_path.read_text(encoding="utf-8")
                self._texts = raw.split("\n<SEP>\n") if raw.strip() else []
            return index
        return faiss.IndexFlatL2(self._dim)
