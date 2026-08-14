from __future__ import annotations

import mimetypes
import os
import sys
from pathlib import Path
from typing import Iterable, Iterator, List

try:
    from .models import FileMetadata
except ImportError:  # pragma: no cover
    from models import FileMetadata

SUPPORTED_TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".c",
    ".cpp",
    ".json",
    ".csv",
    ".log",
    ".ini",
    ".yaml",
    ".yml",
    ".toml",
    ".html",
    ".htm",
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
    ".doc",
    ".docx",
    ".rtf",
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
    "dist",
    "build",
    "__pycache__",
    ".git",
    ".ssh",
    ".vscode",
    ".idea",
    "Library",
    "System Volume Information",
}

MAX_FILE_SIZE_BYTES = 5_000_000
MAX_METADATA_FILE_SIZE_BYTES = 100_000_000


def default_roots() -> List[Path]:
    roots: List[Path] = [Path.home()]
    if sys.platform == "win32":
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            candidate = Path(f"{letter}:\\")
            if candidate.exists() and os.access(candidate, os.R_OK):
                roots.append(candidate)
    elif Path("/").exists():
        roots.append(Path("/"))

    unique_roots: List[Path] = []
    seen = set()
    for root in roots:
        normalized = str(root.resolve()) if root.exists() else str(root)
        if normalized not in seen:
            seen.add(normalized)
            unique_roots.append(root)
    return unique_roots


def file_type(path: Path) -> str:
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
        ".pdf": "PDF",
        ".doc": "Word",
        ".docx": "Word",
        ".rtf": "Rich Text",
        ".xlsx": "Excel",
    }
    return mapping.get(suffix, suffix.upper().lstrip(".") or "File")


def is_supported_file(path: Path, max_file_size: int = MAX_FILE_SIZE_BYTES) -> bool:
    if path.is_symlink() or not path.is_file():
        return False
    try:
        size = path.stat().st_size
    except OSError:
        return False
    suffix = path.suffix.lower()
    if suffix in METADATA_ONLY_EXTENSIONS:
        return size <= MAX_METADATA_FILE_SIZE_BYTES
    if size > max_file_size:
        return False
    if suffix in SUPPORTED_TEXT_EXTENSIONS:
        return True

    guessed, _ = mimetypes.guess_type(str(path))
    return bool(guessed and guessed.startswith("text"))


def scan_roots(roots: Iterable[Path], max_file_size: int = MAX_FILE_SIZE_BYTES) -> Iterator[FileMetadata]:
    for root in roots:
        if not root.exists() or not os.access(root, os.R_OK):
            continue
        for root_dir, dirnames, filenames in os.walk(root, topdown=True):
            dirnames[:] = [
                dirname
                for dirname in dirnames
                if dirname not in EXCLUDED_DIRECTORIES
                and not dirname.startswith("~")
                and not dirname.startswith(".")
            ]
            for filename in filenames:
                path = Path(root_dir) / filename
                if not is_supported_file(path, max_file_size=max_file_size):
                    continue
                try:
                    stat = path.stat()
                except OSError:
                    continue
                yield FileMetadata(
                    path=str(path),
                    name=filename,
                    extension=path.suffix.lower(),
                    modified_ts=stat.st_mtime,
                    size=stat.st_size,
                    type=file_type(path),
                )
