from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

try:
    import faiss  # type: ignore
except ImportError:  # pragma: no cover
    faiss = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:  # pragma: no cover
    SentenceTransformer = None  # type: ignore


class EmbeddingProvider:
    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2", fallback_dim: int = 384):
        self.model_name = model_name
        self.dimension = fallback_dim
        self.mode = "hashing"
        self.model = None

        if SentenceTransformer is not None:
            try:
                self.model = SentenceTransformer(model_name)
                probe = self.model.encode(["probe"], normalize_embeddings=True, convert_to_numpy=True)
                self.dimension = int(probe.shape[1])
                self.mode = "sentence-transformers"
            except Exception:
                self.model = None

    def encode_texts(self, texts: list[str]) -> np.ndarray:
        prepared = [text.strip() or " " for text in texts]
        if self.model is not None:
            return self.model.encode(
                prepared,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            ).astype("float32")

        vectors = np.vstack([self._hash_embed(text) for text in prepared]).astype("float32")
        return self._normalize(vectors)

    def similarity(self, left: str, right: str) -> float:
        if not left.strip() and not right.strip():
            return 1.0
        embeddings = self.encode_texts([left, right])
        return float(np.dot(embeddings[0], embeddings[1]))

    def _hash_embed(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dimension, dtype="float32")
        tokens = re.findall(r"\w+", text.lower(), re.UNICODE)
        if not tokens:
            return vector
        for token in tokens:
            vector[hash(token) % self.dimension] += 1.0
        return vector

    def _normalize(self, matrix: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return matrix / norms


class RetrievalService:
    def __init__(self, data_path: str | Path | None = None):
        self.data_path = Path(data_path) if data_path else Path(__file__).resolve().parents[1] / "data" / "mock_laws.json"
        self.embedding_provider = EmbeddingProvider()
        self.entries = self._load_entries()
        self.entry_embeddings = self.embedding_provider.encode_texts([entry["text"] for entry in self.entries])
        self.index = self._build_index()

    def _load_entries(self) -> list[dict[str, Any]]:
        payload = json.loads(self.data_path.read_text(encoding="utf-8"))
        entries: list[dict[str, Any]] = []
        for law in payload:
            for article in law["articles"]:
                entries.append(
                    {
                        "law_name": law["law_name"],
                        "article": article["article"],
                        "text": article["text"],
                    }
                )
        return entries

    def _build_index(self) -> Any:
        if faiss is None:
            return None
        index = faiss.IndexFlatIP(self.embedding_provider.dimension)
        index.add(self.entry_embeddings)
        return index

    def find_relevant_laws(self, changed_text: str, top_k: int = 3) -> list[dict[str, Any]]:
        if not changed_text.strip():
            return [{"npa_text": changed_text, "law_matches": []}]

        query_vector = self.embedding_provider.encode_texts([changed_text])
        if self.index is not None:
            scores, positions = self.index.search(query_vector, top_k)
            pairs = zip(scores[0], positions[0])
        else:
            similarities = np.dot(self.entry_embeddings, query_vector[0])
            top_indices = np.argsort(similarities)[::-1][:top_k]
            pairs = ((float(similarities[idx]), int(idx)) for idx in top_indices)

        law_matches: list[dict[str, Any]] = []
        for score, position in pairs:
            if position < 0:
                continue
            entry = self.entries[position]
            law_matches.append(
                {
                    "law_name": entry["law_name"],
                    "article": entry["article"],
                    "text": entry["text"],
                    "score": round(float(score), 3),
                }
            )

        return [{"npa_text": changed_text, "law_matches": law_matches}]


@lru_cache(maxsize=1)
def get_retrieval_service() -> RetrievalService:
    return RetrievalService()

