from __future__ import annotations

import re
from pathlib import Path
from typing import List

try:
    from .models import Document, DocumentChunk, FileMetadata
    from .scanner import SUPPORTED_TEXT_EXTENSIONS
except ImportError:  # pragma: no cover
    from models import Document, DocumentChunk, FileMetadata
    from scanner import SUPPORTED_TEXT_EXTENSIONS

MAX_READ_BYTES = 500_000
MAX_SNIPPET_CHARS = 400
DEFAULT_CHUNK_CHARS = 1_200
DEFAULT_CHUNK_OVERLAP = 180


class DocumentParser:
    def parse(self, metadata: FileMetadata) -> Document:
        path = Path(metadata.path)
        if path.suffix.lower() not in SUPPORTED_TEXT_EXTENSIONS:
            return Document(metadata=metadata, text="")

        try:
            with path.open("rb") as handle:
                raw_bytes = handle.read(MAX_READ_BYTES)
        except OSError:
            return Document(metadata=metadata, text="")

        text = raw_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n").strip()
        return Document(metadata=metadata, text=text)


class DocumentChunker:
    def __init__(self, chunk_chars: int = DEFAULT_CHUNK_CHARS, overlap: int = DEFAULT_CHUNK_OVERLAP) -> None:
        self.chunk_chars = chunk_chars
        self.overlap = overlap

    def chunk(self, document: Document) -> List[DocumentChunk]:
        text = normalize_whitespace(document.text)
        if not text:
            return []

        chunks: List[DocumentChunk] = []
        start = 0
        chunk_index = 0
        while start < len(text):
            end = min(start + self.chunk_chars, len(text))
            if end < len(text):
                boundary = max(text.rfind("\n", start, end), text.rfind(". ", start, end), text.rfind(" ", start, end))
                if boundary > start + int(self.chunk_chars * 0.55):
                    end = boundary + 1

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        id=f"{document.metadata.path}:{chunk_index}",
                        path=document.metadata.path,
                        name=document.metadata.name,
                        extension=document.metadata.extension,
                        text=chunk_text,
                        chunk_index=chunk_index,
                        modified_ts=document.metadata.modified_ts,
                        size=document.metadata.size,
                    )
                )
                chunk_index += 1

            if end >= len(text):
                break
            start = max(end - self.overlap, start + 1)

        return chunks


def normalize_whitespace(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text).strip()


def make_snippet(text: str, max_chars: int = MAX_SNIPPET_CHARS) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[:max_chars].rsplit(" ", 1)[0] + "..."
