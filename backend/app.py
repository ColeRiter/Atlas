import os
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

try:
    from .search import FileIndexer, RAGPipeline
except ImportError:  # pragma: no cover
    from search import FileIndexer, RAGPipeline


class SearchRequest(BaseModel):
    query: str
    top: Optional[int] = 20
    rerank: Optional[bool] = False


class SearchResponseItem(BaseModel):
    id: str
    path: str
    name: str
    modified: str
    size: int
    preview: str
    score: float
    type: str
    icon: str
    accent: str
    metadata: List[str]


class RefreshResponse(BaseModel):
    entries: int
    refreshed: bool


class AskRequest(BaseModel):
    question: str
    top: Optional[int] = 5


class AskResponse(BaseModel):
    answer: str
    sources: List[dict]


class SummaryRequest(BaseModel):
    path: str
    question: Optional[str] = None
    top: Optional[int] = 8


app = FastAPI(title="Atlas Local Search")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_scan_roots() -> List[Path]:
    raw_roots = os.environ.get("ATLAS_SCAN_ROOTS", "").strip()
    if not raw_roots:
        return FileIndexer.default_roots()

    parsed = [Path(root.strip()).expanduser() for root in raw_roots.split(";") if root.strip()]
    valid_roots = [root for root in parsed if root.exists() and os.access(root, os.R_OK)]
    return valid_roots or FileIndexer.default_roots()


indexer = FileIndexer()
indexer.refresh(get_scan_roots())
rag_pipeline = RAGPipeline(indexer=indexer)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "indexed_entries": len(indexer.entries),
        "indexed_chunks": len(indexer.store.chunks),
    }


@app.post("/refresh", response_model=RefreshResponse)
def refresh() -> RefreshResponse:
    indexer.refresh(get_scan_roots())
    return RefreshResponse(entries=len(indexer.entries), refreshed=True)


@app.post("/search", response_model=List[SearchResponseItem])
def search(request: SearchRequest) -> List[SearchResponseItem]:
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query must not be empty")

    results = indexer.search(request.query, top=request.top or 20)

    return [
        SearchResponseItem(
            id=result.path,
            path=result.path,
            name=result.name,
            modified=result.modified,
            size=result.size,
            preview=result.snippet,
            score=result.score,
            type=result.type,
            icon=result.icon,
            accent=result.accent,
            metadata=result.metadata,
        )
        for result in results
    ]


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question must not be empty")

    response = rag_pipeline.answer_question(request.question, top=request.top or 5)
    return AskResponse(answer=response["answer"], sources=response["sources"])


@app.post("/summarize/file", response_model=AskResponse)
def summarize_file(request: SummaryRequest) -> AskResponse:
    path = Path(request.path).expanduser()
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="File was not found")

    response = rag_pipeline.summarize_file(str(path), question=request.question, top=request.top or 8)
    return AskResponse(answer=response["answer"], sources=response["sources"])


@app.post("/summarize/folder", response_model=AskResponse)
def summarize_folder(request: SummaryRequest) -> AskResponse:
    path = Path(request.path).expanduser()
    if not path.exists() or not path.is_dir():
        raise HTTPException(status_code=404, detail="Folder was not found")

    response = rag_pipeline.summarize_folder(str(path), question=request.question, top=request.top or 10)
    return AskResponse(answer=response["answer"], sources=response["sources"])

