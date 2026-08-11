from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from search import FileIndexer, LLMClient


class SearchRequest(BaseModel):
    query: str
    top: Optional[int] = 20
    rerank: Optional[bool] = True


class SearchResponseItem(BaseModel):
    id: str
    path: str
    name: str
    modified: float
    size: int
    snippet: str
    score: float


class RefreshResponse(BaseModel):
    entries: int
    refreshed: bool


app = FastAPI(title="Atlas Local Search")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

indexer = FileIndexer()
indexer.refresh(FileIndexer.default_roots())


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "indexed_entries": len(indexer.entries)}


@app.post("/refresh", response_model=RefreshResponse)
def refresh() -> RefreshResponse:
    indexer.refresh(FileIndexer.default_roots())
    return RefreshResponse(entries=len(indexer.entries), refreshed=True)


@app.post("/search", response_model=List[SearchResponseItem])
def search(request: SearchRequest) -> List[SearchResponseItem]:
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query must not be empty")

    results = indexer.search(request.query, top=request.top)

    if request.rerank:
        try:
            llm = LLMClient()
            results = llm.rerank(request.query, results)
        except ValueError:
            pass

    return [
        SearchResponseItem(
            id=result.path,
            path=result.path,
            name=result.name,
            modified=result.modified,
            size=result.size,
            snippet=result.snippet,
            score=result.score,
        )
        for result in results
    ]

