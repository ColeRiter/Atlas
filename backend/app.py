import os
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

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
    return {"status": "ok", "indexed_entries": len(indexer.entries)}


@app.post("/refresh", response_model=RefreshResponse)
def refresh() -> RefreshResponse:
    indexer.refresh(get_scan_roots())
    return RefreshResponse(entries=len(indexer.entries), refreshed=True)


@app.post("/search", response_model=List[SearchResponseItem])
def search(request: SearchRequest) -> List[SearchResponseItem]:
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query must not be empty")

    results = indexer.search(request.query, top=request.top)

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

