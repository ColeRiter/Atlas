from __future__ import annotations

import json
import mimetypes
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import openai

from datetime import datetime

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
    modified: float
    size: int
    snippet: str = ""
    score: float = 0.0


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
                snippet = self._read_snippet(filepath)
                self.entries.append(
                    FileEntry(
                        path=str(filepath),
                        name=filename,
                        modified=filepath.stat().st_mtime,
                        size=filepath.stat().st_size,
                        snippet=snippet,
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
        if suffix in DEFAULT_TEXT_EXTENSIONS:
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
        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY must be set to use LLM reranking")
        openai.api_key = key
        self.model = model

    def rerank(self, query: str, candidates: List[FileEntry]) -> List[FileEntry]:
        if not candidates:
            return candidates

        safe_candidates = [
            {
                "name": candidate.name,
                "path": candidate.path,
                "snippet": candidate.snippet,
                "score": candidate.score,
            }
            for candidate in candidates
        ]

        system_prompt = (
            "You are a secure local search assistant. Use only the provided file names, paths, and snippets to rank relevance. "
            "Do not expose any full file contents beyond a brief safe snippet, and do not invent additional file data."
        )
        user_prompt = (
            "Rank these candidate results for the search query below. Return a JSON array of objects with path and score only. "
            "Do not include any text outside the JSON array.\n\n"
            f"Query: {query}\n\n"
            f"Candidates: {json.dumps(safe_candidates, ensure_ascii=False)}"
        )

        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.0,
            max_tokens=300,
        )

        text = response.choices[0].message.content.strip()
        try:
            ranking = json.loads(text)
        except json.JSONDecodeError:
            return candidates

        ordered = []
        lookup = {candidate.path: candidate for candidate in candidates}
        for item in ranking:
            path = item.get("path")
            if path in lookup:
                ordered.append(lookup[path])

        ordered.extend([candidate for candidate in candidates if candidate.path not in {item.path for item in ordered}])
        return ordered
