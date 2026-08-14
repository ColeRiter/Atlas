from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List


@dataclass(frozen=True)
class FileMetadata:
    path: str
    name: str
    extension: str
    modified_ts: float
    size: int
    type: str

    @property
    def modified(self) -> str:
        return datetime.fromtimestamp(self.modified_ts).strftime("%b %d, %Y")

    @property
    def signature(self) -> tuple[float, int]:
        return (self.modified_ts, self.size)


@dataclass
class Document:
    metadata: FileMetadata
    text: str


@dataclass
class DocumentChunk:
    id: str
    path: str
    name: str
    extension: str
    text: str
    chunk_index: int
    modified_ts: float
    size: int
    keywords: set[str] = field(default_factory=set)
    embedding: dict[str, float] = field(default_factory=dict)

    @property
    def citation_label(self) -> str:
        return f"{Path(self.path).name}#{self.chunk_index + 1}"


@dataclass
class SearchHit:
    chunk: DocumentChunk
    score: float
    keyword_score: float = 0.0
    semantic_score: float = 0.0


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
    icon: str = "FILE"
    accent: str = "#7c3aed"
    metadata: List[str] = field(default_factory=list)
