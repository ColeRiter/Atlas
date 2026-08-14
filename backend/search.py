from __future__ import annotations

import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

try:
    from .database import InMemoryVectorStore
    from .llm import LocalFallbackProvider
    from .models import DocumentChunk, FileEntry, FileMetadata, SearchHit
    from .parser import DocumentChunker, DocumentParser, make_snippet
    from .scanner import MAX_FILE_SIZE_BYTES, default_roots, scan_roots
except ImportError:  # pragma: no cover
    from database import InMemoryVectorStore
    from llm import LocalFallbackProvider
    from models import DocumentChunk, FileEntry, FileMetadata, SearchHit
    from parser import DocumentChunker, DocumentParser, make_snippet
    from scanner import MAX_FILE_SIZE_BYTES, default_roots, scan_roots

MAX_CONTEXT_CHARS = 7_000


def icon_for_type(file_type: str) -> str:
    icons = {
        "Markdown": "MD",
        "Text": "TXT",
        "Python": "PY",
        "JSON": "{}",
        "CSV": "CSV",
        "Log": "LOG",
        "HTML": "HTML",
        "JavaScript": "JS",
        "TypeScript": "TS",
        "React": "RX",
        "Java": "JAVA",
        "C": "C",
        "C++": "C++",
        "Header": "H",
        "Shell": "SH",
        "PowerShell": "PS",
        "XML": "XML",
        "Config": "CFG",
        "Env": "ENV",
        "YAML": "YAML",
        "TOML": "TOML",
        "PDF": "PDF",
        "Word": "DOC",
        "Rich Text": "RTF",
        "Excel": "XLS",
    }
    return icons.get(file_type, "FILE")


def accent_for_type(file_type: str) -> str:
    accents = {
        "Markdown": "#a78bfa",
        "Text": "#60a5fa",
        "Python": "#10b981",
        "JSON": "#f97316",
        "CSV": "#f59e0b",
        "Log": "#64748b",
        "HTML": "#f43f5e",
        "JavaScript": "#facc15",
        "TypeScript": "#22d3ee",
        "React": "#38bdf8",
        "Java": "#f97316",
        "C": "#2563eb",
        "C++": "#2563eb",
        "Shell": "#4ade80",
        "PowerShell": "#0ea5e9",
        "XML": "#fb7185",
        "Config": "#7c3aed",
        "Env": "#7c3aed",
        "YAML": "#22c55e",
        "TOML": "#22c55e",
        "PDF": "#f472b6",
        "Word": "#60a5fa",
        "Rich Text": "#60a5fa",
        "Excel": "#14b8a6",
    }
    return accents.get(file_type, "#7c3aed")


class FileIndexer:
    def __init__(self, max_file_size: int = MAX_FILE_SIZE_BYTES) -> None:
        self.max_file_size = max_file_size
        self.entries: List[FileEntry] = []
        self.last_scan: float = 0.0
        self.parser = DocumentParser()
        self.chunker = DocumentChunker()
        self.store = InMemoryVectorStore()
        self._metadata_by_path: Dict[str, FileMetadata] = {}
        self._signature_cache: Dict[str, tuple[float, int]] = {}
        self._entry_by_path: Dict[str, FileEntry] = {}

    @staticmethod
    def default_roots() -> List[Path]:
        return default_roots()

    def refresh(self, roots: Optional[List[Path]] = None) -> None:
        scan_paths = roots or [Path.home()]
        seen_paths = set()

        for metadata in scan_roots(scan_paths, max_file_size=self.max_file_size):
            seen_paths.add(metadata.path)
            cached_signature = self._signature_cache.get(metadata.path)
            if cached_signature == metadata.signature and metadata.path in self._entry_by_path:
                continue
            self._index_file(metadata)

        removed_paths = set(self._metadata_by_path) - seen_paths
        for path in removed_paths:
            self._metadata_by_path.pop(path, None)
            self._signature_cache.pop(path, None)
            self._entry_by_path.pop(path, None)
            self.store.remove_path(path)

        self.entries = sorted(self._entry_by_path.values(), key=lambda entry: entry.modified_ts, reverse=True)
        self.last_scan = max((entry.modified_ts for entry in self.entries), default=0.0)

    def _index_file(self, metadata: FileMetadata) -> None:
        document = self.parser.parse(metadata)
        chunks = self.chunker.chunk(document)
        self.store.remove_path(metadata.path)
        self.store.upsert(chunks)

        snippet = make_snippet(document.text) if document.text else ""
        entry = FileEntry(
            path=metadata.path,
            name=metadata.name,
            modified_ts=metadata.modified_ts,
            modified=metadata.modified,
            size=metadata.size,
            snippet=snippet,
            type=metadata.type,
            icon=icon_for_type(metadata.type),
            accent=accent_for_type(metadata.type),
            metadata=self._metadata_for_path(metadata),
        )
        self._metadata_by_path[metadata.path] = metadata
        self._signature_cache[metadata.path] = metadata.signature
        self._entry_by_path[metadata.path] = entry

    @staticmethod
    def _metadata_for_path(metadata: FileMetadata) -> List[str]:
        size_label = f"{max(1, int(metadata.size / 1024))} KB" if metadata.size else "0 KB"
        return [size_label, metadata.extension.lstrip(".") or "file", metadata.modified]

    def search(self, query: str, top: int = 20, mode: str = "hybrid") -> List[FileEntry]:
        hits = self.retrieve(query, top=top * 3, mode=mode)
        best_by_path: Dict[str, SearchHit] = {}
        for hit in hits:
            previous = best_by_path.get(hit.chunk.path)
            if previous is None or hit.score > previous.score:
                best_by_path[hit.chunk.path] = hit

        results_by_path: Dict[str, FileEntry] = {}
        for path, hit in best_by_path.items():
            entry = self._entry_by_path.get(path)
            if not entry:
                continue
            results_by_path[path] = self._copy_entry(
                entry,
                score=round(hit.score, 3),
                snippet=make_snippet(hit.chunk.text) or entry.snippet,
            )

        for entry in self._metadata_matches(query):
            existing = results_by_path.get(entry.path)
            if existing is None or entry.score > existing.score:
                results_by_path[entry.path] = entry

        results = list(results_by_path.values())
        results.sort(key=lambda item: item.score, reverse=True)
        return results[:top]

    def _metadata_matches(self, query: str) -> List[FileEntry]:
        normalized_query = self._normalize(query)
        query_tokens = set(re.findall(r"[A-Za-z0-9_+#.-]+", normalized_query))
        matches: List[FileEntry] = []
        for entry in self.entries:
            name_text = self._normalize(entry.name)
            path_text = self._normalize(entry.path)
            metadata_text = self._normalize(" ".join(entry.metadata))
            score = 0.0

            if normalized_query and normalized_query in name_text:
                score += 18.0
            if normalized_query and normalized_query in path_text:
                score += 10.0
            if normalized_query and normalized_query in metadata_text:
                score += 2.0

            for token in query_tokens:
                if token in name_text:
                    score += 4.0
                if token in path_text:
                    score += 2.0
                if token in metadata_text:
                    score += 0.5

            if score:
                snippet = entry.snippet or f"Matched by filename or path: {entry.path}"
                matches.append(self._copy_entry(entry, score=round(score, 3), snippet=snippet))
        return matches

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.lower()).strip()

    @staticmethod
    def _copy_entry(entry: FileEntry, score: float, snippet: str) -> FileEntry:
        return FileEntry(
            path=entry.path,
            name=entry.name,
            modified_ts=entry.modified_ts,
            modified=entry.modified,
            size=entry.size,
            snippet=snippet,
            score=score,
            type=entry.type,
            icon=entry.icon,
            accent=entry.accent,
            metadata=entry.metadata,
        )

    def retrieve(self, query: str, top: int = 8, mode: str = "hybrid") -> List[SearchHit]:
        normalized_mode = mode.lower()
        if normalized_mode == "keyword":
            return self.store.keyword_search(query, top=top)
        if normalized_mode == "semantic":
            return self.store.semantic_search(query, top=top)
        return self.store.hybrid_search(query, top=top)

    def chunks_for_file(self, path: str, question: str | None = None, top: int = 6) -> List[DocumentChunk]:
        chunks = self.store.chunks_for_path(path)
        if not question:
            return chunks[:top]
        hits = [hit for hit in self.store.hybrid_search(question, top=top * 4) if hit.chunk.path == path]
        return [hit.chunk for hit in hits[:top]] or chunks[:top]

    def chunks_for_folder(self, folder: str, question: str | None = None, top: int = 10) -> List[DocumentChunk]:
        chunks = self.store.chunks_under_folder(folder)
        if not question:
            return chunks[:top]
        folder_path = Path(folder)
        hits = []
        for hit in self.store.hybrid_search(question, top=top * 6):
            try:
                Path(hit.chunk.path).relative_to(folder_path)
            except ValueError:
                continue
            hits.append(hit)
        return [hit.chunk for hit in hits[:top]] or chunks[:top]


class LLMClient:
    def __init__(self, api_key: Optional[str] = None, model: str | None = None) -> None:
        self.provider = LocalFallbackProvider()
        try:
            try:
                from .llm import OpenAIProvider
            except ImportError:  # pragma: no cover
                from llm import OpenAIProvider

            self.provider = OpenAIProvider(api_key=api_key, model=model or os.getenv("ATLAS_MODEL", "gpt-4o-mini"))
        except (ImportError, RuntimeError, ValueError):
            self.provider = LocalFallbackProvider()

    def rerank(self, query: str, results: List[FileEntry]) -> List[FileEntry]:
        return sorted(results, key=lambda item: (item.score, len(item.snippet)), reverse=True)

    def answer(self, question: str, context: List[str], sources: List[Dict[str, Any]]) -> str:
        return self.provider.answer(question, context, sources)


class RAGPipeline:
    def __init__(self, indexer: FileIndexer, llm_client: Optional[LLMClient] = None) -> None:
        self.indexer = indexer
        self.llm_client = llm_client or LLMClient()

    def answer_question(self, question: str, top: int = 5) -> Dict[str, Any]:
        hits = self.indexer.retrieve(question, top=top, mode="hybrid")
        return self._answer_from_hits(question, hits)

    def summarize_file(self, path: str, question: str | None = None, top: int = 6) -> Dict[str, Any]:
        prompt = question or "Summarize this file, explain what it does, and identify important functions or classes."
        chunks = self.indexer.chunks_for_file(path, question=prompt, top=top)
        hits = [SearchHit(chunk=chunk, score=float(top - index)) for index, chunk in enumerate(chunks)]
        return self._answer_from_hits(prompt, hits)

    def summarize_folder(self, folder: str, question: str | None = None, top: int = 10) -> Dict[str, Any]:
        prompt = question or "What is this project? Give a concise overview using the files in this folder."
        chunks = self.indexer.chunks_for_folder(folder, question=prompt, top=top)
        hits = [SearchHit(chunk=chunk, score=float(top - index)) for index, chunk in enumerate(chunks)]
        return self._answer_from_hits(prompt, hits)

    def _answer_from_hits(self, question: str, hits: List[SearchHit]) -> Dict[str, Any]:
        selected = self._select_context(hits)
        context = [self._format_context(hit.chunk) for hit in selected]
        sources = self._sources_from_hits(selected)
        answer = self.llm_client.answer(question, context, sources)
        return {"answer": answer, "sources": sources, "context": context}

    def _select_context(self, hits: List[SearchHit]) -> List[SearchHit]:
        selected: List[SearchHit] = []
        total_chars = 0
        seen = set()
        for hit in hits:
            key = (hit.chunk.path, hit.chunk.chunk_index)
            if key in seen:
                continue
            if total_chars + len(hit.chunk.text) > MAX_CONTEXT_CHARS and selected:
                break
            selected.append(hit)
            seen.add(key)
            total_chars += len(hit.chunk.text)
        return selected

    @staticmethod
    def _format_context(chunk: DocumentChunk) -> str:
        return f"[{chunk.path} | chunk {chunk.chunk_index + 1}]\n{chunk.text}"

    @staticmethod
    def _sources_from_hits(hits: List[SearchHit]) -> List[Dict[str, Any]]:
        by_path: Dict[str, Dict[str, Any]] = {}
        for hit in hits:
            source = by_path.setdefault(
                hit.chunk.path,
                {
                    "path": hit.chunk.path,
                    "name": hit.chunk.name,
                    "type": hit.chunk.extension.lstrip(".") or "file",
                    "score": round(hit.score, 3),
                    "snippets": [],
                },
            )
            source["score"] = max(source["score"], round(hit.score, 3))
            if len(source["snippets"]) < 2:
                source["snippets"].append(make_snippet(hit.chunk.text, max_chars=260))
        return sorted(by_path.values(), key=lambda item: item["score"], reverse=True)
