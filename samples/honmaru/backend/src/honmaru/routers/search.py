"""Semantic search endpoint: GET /api/search?q=&limit="""

from typing import Annotated

from fastapi import APIRouter, Query, Request

from ..schemas import SearchResponse, SearchResultItem

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("", response_model=SearchResponse)
async def search(
    request: Request,
    q: Annotated[str, Query(min_length=1, max_length=500)],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> SearchResponse:
    service = request.app.state.embed
    results = await service.search(q, limit=limit)
    return SearchResponse(
        items=[SearchResultItem(**r) for r in results],
        total=len(results),
        query=q,
    )
