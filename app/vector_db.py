from __future__ import annotations

import json
import pickle
from pathlib import Path

import faiss
import numpy as np

from app.chunking import CodeChunk
from app.config import get_settings


class VectorStore:
    """FAISS-backed local vector store with metadata persistence."""

    def __init__(self, repo_id: str):
        self.repo_id = repo_id
        self.settings = get_settings()
        self.root = self.settings.vector_store_dir / repo_id
        self.index_path = self.root / "index.faiss"
        self.meta_path = self.root / "metadata.pkl"
        self.manifest_path = self.root / "manifest.json"
        self._embedder: SentenceTransformer | None = None
        self.index: faiss.Index | None = None
        self.metadata: list[dict] = []

    @property
    def embedder(self):
        if self._embedder is None:
            from sentence_transformers import SentenceTransformer

            self._embedder = SentenceTransformer(self.settings.embedding_model)
        return self._embedder

    def build(self, chunks: list[CodeChunk]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        texts = [chunk.text for chunk in chunks]
        if not texts:
            raise ValueError("No chunks were produced for indexing.")
        embeddings = self.embedder.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        matrix = np.asarray(embeddings, dtype="float32")
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        faiss.write_index(index, str(self.index_path))
        self.metadata = [{**chunk.metadata, "text": chunk.text} for chunk in chunks]
        with self.meta_path.open("wb") as handle:
            pickle.dump(self.metadata, handle)
        self.manifest_path.write_text(
            json.dumps({"repo_id": self.repo_id, "chunks": len(chunks), "embedding_model": self.settings.embedding_model}, indent=2),
            encoding="utf-8",
        )
        self.index = index

    def load(self) -> None:
        if not self.index_path.exists() or not self.meta_path.exists():
            raise FileNotFoundError(f"Vector store not found for repo_id={self.repo_id}")
        self.index = faiss.read_index(str(self.index_path))
        with self.meta_path.open("rb") as handle:
            self.metadata = pickle.load(handle)

    def search(self, query: str, top_k: int | None = None) -> list[dict]:
        if self.index is None:
            self.load()
        assert self.index is not None
        top_k = top_k or self.settings.retrieval_top_k
        query_embedding = self.embedder.encode([query], normalize_embeddings=True, show_progress_bar=False)
        scores, indices = self.index.search(np.asarray(query_embedding, dtype="float32"), top_k)
        results: list[dict] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            item = dict(self.metadata[int(idx)])
            item["score"] = float(score)
            results.append(item)
        return results
