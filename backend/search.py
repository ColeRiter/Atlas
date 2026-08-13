from __future__ import annotations

import mimetypes
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from llm import LocalFallbackProvider

DEFAULT_TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".py",
    ".json",
    ".csv",
    ".log",
    ".ini",
    ".yaml",
    ".yml",
    ".toml",
    ".html",
    ".htm",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".rs",
    ".java",
    ".c", 
    ".cpp",
    ".h",
    ".sh",
    ".bat",
    ".ps1",
    ".xml",
    ".cfg",
    ".env",
}

METADATA_ONLY_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".xlsx",
    ".pptx",
    ".ppt",
    ".zip",
    ".rar",
}

EXCLUDED_DIRECTORIES = {
    "Windows",
    "Program Files",
    "Program Files (x86)",
    "ProgramData",
    "AppData",
    "node_modules",
    ".git",
    ".ssh",
    ".vscode",
    ".idea",
    "Library",
    "System Volume Information",
}

MAX_SNIPPET_CHARS = 400
MAX_READ_BYTES = 200_000
MAX_FILE_SIZE_BYTES = 5_000_000


@dataclass
class FileEntry:
    path: str
    name: str
    modified_ts: float
    modified: str
    size: int
    snippet: str = ""
    score: float = 0.0
    type: str = "File"
    icon: str = "📄"
    accent: str = "#7c3aed"
    metadata: List[str] = field(default_factory=list)


class FileIndexer:
    def __init__(self, max_file_size: int = MAX_FILE_SIZE_BYTES) -> None:
        self.max_file_size = max_file_size
        self.entries: List[FileEntry] = []
        self.last_scan: float = 0.0

    @staticmethod
    def default_roots() -> List[Path]:
        roots: List[Path] = [Path.home()]
        if sys.platform == "win32":
            for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                candidate = Path(f"{letter}:\\")
                if candidate.exists() and os.access(candidate, os.R_OK):
                    roots.append(candidate)
        elif Path("/").exists():
            roots.append(Path("/"))
        unique_roots = []
        seen = set()
        for root in roots:
            normalized = str(root.resolve()) if root.exists() else str(root)
            if normalized not in seen:
                seen.add(normalized)
                unique_roots.append(root)
        return unique_roots

    def refresh(self, roots: Optional[List[Path]] = None) -> None:
        self.entries = []
        scan_paths = roots or [Path.home()]
        for root in scan_paths:
            if not root.exists() or not os.access(root, os.R_OK):
                continue
            self._scan_root(root)
        self.last_scan = os.path.getmtime(scan_paths[0].as_posix()) if scan_paths else 0.0

    def _scan_root(self, root: Path) -> None:
        for root_dir, dirnames, filenames in os.walk(root, topdown=True):
            dirnames[:] = [
                d
                for d in dirnames
                if d not in EXCLUDED_DIRECTORIES and not d.startswith("~") and not d.startswith(".")
            ]
            for filename in filenames:
                filepath = Path(root_dir) / filename
                if not self._include_file(filepath):
                    continue
                file_stat = filepath.stat()
                modified_ts = file_stat.st_mtime
                file_type = self._file_type(filepath)
                snippet = self._read_snippet(filepath) if filepath.suffix.lower() in DEFAULT_TEXT_EXTENSIONS else ""
                self.entries.append(
                    FileEntry(
                        path=str(filepath),
                        name=filename,
                        modified_ts=modified_ts,
                        modified=self._format_modified(modified_ts),
                        size=file_stat.st_size,
                        snippet=snippet,
                        type=file_type,
                        icon=self._icon_for_type(file_type),
                        accent=self._accent_for_type(file_type),
                        metadata=self._metadata_for_path(filepath, file_stat.st_size, modified_ts),
                    )
                )

    def _include_file(self, path: Path) -> bool:
        if path.is_symlink() or not path.is_file():
            return False
        try:
            size = path.stat().st_size
        except OSError:
            return False
        if size > self.max_file_size:
            return False

        suffix = path.suffix.lower()
        if suffix in DEFAULT_TEXT_EXTENSIONS or suffix in METADATA_ONLY_EXTENSIONS:
            return True

        guessed, _ = mimetypes.guess_type(str(path))
        if guessed and guessed.startswith("text"):
            return True

        return False

    def _read_snippet(self, path: Path) -> str:
        try:
            with path.open("rb") as handle:
                raw_bytes = handle.read(MAX_READ_BYTES)
            text = raw_bytes.decode("utf-8", errors="replace")
            text = text.replace("\r\n", "\n").strip()
            if len(text) > MAX_SNIPPET_CHARS:
                text = text[:MAX_SNIPPET_CHARS].rsplit(" ", 1)[0] + "..."
            return text
        except OSError:
            return ""

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.lower()).strip()

    @staticmethod
    def _format_modified(timestamp: float) -> str:
        return datetime.fromtimestamp(timestamp).strftime("%b %d, %Y")

    @staticmethod
    def _file_type(path: Path) -> str:
        suffix = path.suffix.lower()
        mapping = {
            ".md": "Markdown",
            ".txt": "Text",
            ".py": "Python",
            ".json": "JSON",
            ".csv": "CSV",
            ".log": "Log",
            ".html": "HTML",
            ".htm": "HTML",
            ".js": "JavaScript",
            ".ts": "TypeScript",
            ".jsx": "React",
            ".tsx": "React",
            ".rs": "Rust",
            ".java": "Java",
            ".c": "C",
            ".cpp": "C++",
            ".h": "Header",
            ".sh": "Shell",
            ".bat": "Batch",
            ".ps1": "PowerShell",
            ".xml": "XML",
            ".cfg": "Config",
            ".env": "Env",
            ".yml": "YAML",
            ".yaml": "YAML",
            ".toml": "TOML",
            ".jpg": "Image",
            ".jpeg": "Image",
            ".png": "Image",
            ".gif": "Image",
            ".pdf": "PDF",
            ".docx": "Word",
            ".xlsx": "Excel",
        }
        return mapping.get(suffix, suffix.upper().lstrip('.') or "File")

    @staticmethod
    def _icon_for_type(file_type: str) -> str:
        icons = {
            "Markdown": "📝",
            "Text": "📄",
            "Python": "🐍",
            "JSON": "🧾",
            "CSV": "📑",
            "Log": "📋",
            "HTML": "🌐",
            "JavaScript": "✨",
            "TypeScript": "🔷",
            "React": "⚛️",
            "Rust": "🦀",
            "Java": "☕",
            "C": "🔧",
            "C++": "🚀",
            "Shell": "💻",
            "Batch": "📄",
            "PowerShell": "🔷",
            "XML": "📜",
            "Config": "⚙️",
            "Env": "🔒",
            "YAML": "📘",
            "TOML": "📘",
            "Image": "🖼️",
            "PDF": "📄",
            "Word": "📄",
            "Excel": "📊",
        }
        return icons.get(file_type, "📄")

    @staticmethod
    def _accent_for_type(file_type: str) -> str:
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
            "Rust": "#f97316",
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
            "Image": "#f87171",
            "PDF": "#f472b6",
            "Word": "#60a5fa",
            "Excel": "#14b8a6",
        }
        return accents.get(file_type, "#7c3aed")

    @staticmethod
    def _metadata_for_path(path: Path, size: int, modified_ts: float) -> List[str]:
        metadata = [
            f"{int(size / 1024)} KB",
            path.suffix.lower().lstrip(".") or "file",
        ]
        return metadata

    def search(self, query: str, top: int = 20) -> List[FileEntry]:
        normalized_query = self._normalize(query)
        query_tokens = set(re.findall(r"\w+", normalized_query))
        for entry in self.entries:
            score = 0.0
            name_text = self._normalize(entry.name)
            path_text = self._normalize(entry.path)
            snippet_text = self._normalize(entry.snippet)

            if normalized_query in name_text:
                score += 10.0
            if normalized_query in path_text:
                score += 8.0
            if normalized_query in snippet_text:
                score += 6.0

            for token in query_tokens:
                if token and token in name_text:
                    score += 2.0
                if token and token in path_text:
                    score += 1.5
                if token and token in snippet_text:
                    score += 1.0

            entry.score = score

        candidates = [entry for entry in self.entries if entry.score > 0]
        candidates.sort(key=lambda item: item.score, reverse=True)
        return candidates[:top]


class LLMClient:
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini") -> None:
        self.provider = LocalFallbackProvider()
        try:
            from llm import OpenAIProvider

            self.provider = OpenAIProvider(api_key=api_key, model=model)
        except (ImportError, RuntimeError, ValueError):
            self.provider = LocalFallbackProvider()

    def rerank(self, query: str, results: List[FileEntry]) -> List[FileEntry]:
        if not results:
            return results
        ranked = sorted(results, key=lambda item: (item.score, len(item.snippet)), reverse=True)
        return ranked

    def answer(self, question: str, context: List[str], sources: List[Dict[str, Any]]) -> str:
        return self.provider.answer(question, context, sources)


class RAGPipeline:
    def __init__(self, indexer: FileIndexer, llm_client: Optional[LLMClient] = None) -> None:
        self.indexer = indexer
        self.llm_client = llm_client or LLMClient()

    def _build_context(self, question: str, top: int = 5) -> List[Dict[str, Any]]:
        matches = self.indexer.search(question, top=top)
        if not matches:
            return []

        source_docs: List[Dict[str, Any]] = []
        for match in matches:
            snippet = match.snippet.strip() or "No preview available."
            source_docs.append(
                {
                    "path": match.path,
                    "name": match.name,
                    "type": match.type,
                    "score": match.score,
                    "snippet": snippet,
                }
            )
        return source_docs

    def answer_question(self, question: str, top: int = 5) -> Dict[str, Any]:
        documents = self._build_context(question, top=top)
        context = [f"[{doc['path']}] {doc['snippet']}" for doc in documents]
        sources = [{"path": doc["path"], "name": doc["name"], "type": doc["type"], "score": doc["score"]} for doc in documents]

        answer = self.llm_client.answer(question, context, sources)
        return {
            "answer": answer,
            "sources": sources,
            "context": context,
        }


