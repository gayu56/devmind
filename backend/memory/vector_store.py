from __future__ import annotations

import hashlib
from collections.abc import Sequence

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams

from backend.contracts import Chunk


class VectorStore:
    def __init__(self, url: str, collection: str) -> None:
        # [DevMind] Added: skip remote version checks for local/offline ergonomics.
        self.client = QdrantClient(url=url, timeout=2.0, check_compatibility=False)
        self.collection = collection
        self._fallback_chunks: list[Chunk] = []

    def ensure_collection(self, vector_size: int = 8) -> None:
        try:
            if not self.client.collection_exists(self.collection):
                self.client.create_collection(
                    collection_name=self.collection,
                    vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
                )
        except Exception:
            # [DevMind] Added local fallback for offline/local-only runs.
            return

    @staticmethod
    def make_embedding(text: str, dims: int = 8) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [digest[i] / 255 for i in range(dims)]

    def upsert_chunks(self, chunks: Sequence[Chunk]) -> None:
        points = []
        for idx, chunk in enumerate(chunks):
            vector = self.make_embedding(chunk.content)
            points.append(
                PointStruct(
                    id=idx,
                    vector=vector,
                    payload=chunk.model_dump(),
                )
            )
        try:
            self.ensure_collection()
            self.client.upsert(collection_name=self.collection, points=points)
        except Exception:
            self._fallback_chunks.extend(chunks)

    def search(self, query: str, limit: int = 5) -> list[Chunk]:
        vector = self.make_embedding(query)
        try:
            result = self.client.search(
                collection_name=self.collection,
                query_vector=vector,
                limit=limit,
            )
            out: list[Chunk] = []
            for item in result:
                payload = item.payload or {}
                payload["score"] = float(item.score)
                out.append(Chunk.model_validate(payload))
            return out
        except Exception:
            query_words = {w.lower() for w in query.split() if w.strip()}
            ranked = []
            for chunk in self._fallback_chunks:
                hay = chunk.content.lower()
                score = sum(1 for word in query_words if word in hay)
                ranked.append((score, chunk))
            ranked.sort(key=lambda x: x[0], reverse=True)
            return [item[1] for item in ranked[:limit] if item[0] > 0]
