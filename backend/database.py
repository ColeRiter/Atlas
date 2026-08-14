from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List

try:
    from .models import DocumentChunk, SearchHit
except ImportError:  # pragma: no cover
    from models import DocumentChunk, SearchHit

SEMANTIC_ALIASES = {
    "ai": {"artificial", "intelligence", "llm", "rag", "embedding", "model"},
    "api": {"endpoint", "server", "backend", "flask", "fastapi", "request", "response"},
    "frontend": {"react", "jsx", "tsx", "component", "ui", "vite"},
    "game": {"overwatch", "player", "hero", "map", "match"},
    "kernel": {"linux", "driver", "system", "os", "process", "memory"},
    "machine": {"learning", "ml", "cnn", "tensorflow", "mnist", "pytorch", "model"},
    "project": {"app", "application", "repo", "prototype", "tool", "system"},
    "summer": {"jun", "june", "jul", "july", "aug", "august"},
}


def tokenize(text: str) -> List[str]:
    return [token.lower() for token in re.findall(r"[A-Za-z0-9_+#.-]+", text) if len(token) > 1]


class LocalEmbeddingProvider:
    def embed(self, text: str) -> Dict[str, float]:
        expanded: List[str] = []
        for token in tokenize(text):
            expanded.append(token)
            expanded.extend(SEMANTIC_ALIASES.get(token, set()))

        counts = Counter(expanded)
        norm = math.sqrt(sum(value * value for value in counts.values())) or 1.0
        return {key: value / norm for key, value in counts.items()}


def cosine(left: Dict[str, float], right: Dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    if len(left) > len(right):
        left, right = right, left
    return sum(value * right.get(key, 0.0) for key, value in left.items())


class InMemoryVectorStore:
    def __init__(self, embedding_provider: LocalEmbeddingProvider | None = None) -> None:
        self.embedding_provider = embedding_provider or LocalEmbeddingProvider()
        self.chunks: Dict[str, DocumentChunk] = {}
        self.path_to_chunks: Dict[str, List[str]] = defaultdict(list)

    def clear(self) -> None:
        self.chunks.clear()
        self.path_to_chunks.clear()

    def remove_path(self, path: str) -> None:
        for chunk_id in self.path_to_chunks.pop(path, []):
            self.chunks.pop(chunk_id, None)

    def upsert(self, chunks: Iterable[DocumentChunk]) -> None:
        for chunk in chunks:
            chunk.keywords = set(tokenize(f"{chunk.name} {chunk.path} {chunk.text}"))
            chunk.embedding = self.embedding_provider.embed(f"{chunk.name} {chunk.path} {chunk.text}")
            self.chunks[chunk.id] = chunk
            if chunk.id not in self.path_to_chunks[chunk.path]:
                self.path_to_chunks[chunk.path].append(chunk.id)

    def keyword_search(self, query: str, top: int = 20) -> List[SearchHit]:
        query_text = query.lower().strip()
        query_tokens = tokenize(query)
        hits: List[SearchHit] = []
        for chunk in self.chunks.values():
            haystacks = {
                "name": chunk.name.lower(),
                "path": chunk.path.lower(),
                "text": chunk.text.lower(),
            }
            score = 0.0
            if query_text and query_text in haystacks["name"]:
                score += 12.0
            if query_text and query_text in haystacks["path"]:
                score += 9.0
            if query_text and query_text in haystacks["text"]:
                score += 7.0
            for token in query_tokens:
                if token in haystacks["name"]:
                    score += 2.5
                if token in haystacks["path"]:
                    score += 1.8
                if token in haystacks["text"]:
                    score += 1.0
            if score:
                hits.append(SearchHit(chunk=chunk, score=score, keyword_score=score))
        hits.sort(key=lambda hit: hit.score, reverse=True)
        return hits[:top]

    def semantic_search(self, query: str, top: int = 20) -> List[SearchHit]:
        query_embedding = self.embedding_provider.embed(query)
        hits = [
            SearchHit(
                chunk=chunk,
                score=cosine(query_embedding, chunk.embedding),
                semantic_score=cosine(query_embedding, chunk.embedding),
            )
            for chunk in self.chunks.values()
        ]
        hits = [hit for hit in hits if hit.score > 0]
        hits.sort(key=lambda hit: hit.score, reverse=True)
        return hits[:top]

    def hybrid_search(self, query: str, top: int = 20) -> List[SearchHit]:
        merged: Dict[str, SearchHit] = {}
        for hit in self.keyword_search(query, top=top * 3):
            merged[hit.chunk.id] = hit
        for hit in self.semantic_search(query, top=top * 3):
            existing = merged.get(hit.chunk.id)
            semantic_points = hit.score * 12
            if existing:
                existing.semantic_score = hit.score
                existing.score = existing.keyword_score + semantic_points
            else:
                hit.score = semantic_points
                merged[hit.chunk.id] = hit

        results = list(merged.values())
        results.sort(key=lambda hit: (hit.score, hit.chunk.modified_ts), reverse=True)
        return results[:top]

    def chunks_for_path(self, path: str) -> List[DocumentChunk]:
        return [self.chunks[chunk_id] for chunk_id in self.path_to_chunks.get(path, []) if chunk_id in self.chunks]

    def chunks_under_folder(self, folder: str) -> List[DocumentChunk]:
        folder_path = Path(folder)
        chunks: List[DocumentChunk] = []
        for chunk in self.chunks.values():
            try:
                Path(chunk.path).relative_to(folder_path)
            except ValueError:
                continue
            chunks.append(chunk)
        return chunks
