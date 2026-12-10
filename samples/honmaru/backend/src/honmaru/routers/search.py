"""Semantic search endpoint: GET /api/search?q=&limit="""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import ratelimit
from ..db import get_db
from ..models import Post
from ..schemas import SearchResponse, SearchResultItem

router = APIRouter(prefix="/api/search", tags=["search"])

_RATE_LIMIT = 20       # requests per minute per IP
_RATE_WINDOW = 60.0    # seconds


@router.get("", response_model=SearchResponse)
async def search(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    q: Annotated[str, Query(min_length=1, max_length=500)],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> SearchResponse:
    ip = request.client.host if request.client else "unknown"
    if not await ratelimit.check(ip, limit=_RATE_LIMIT, window_seconds=_RATE_WINDOW):
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded — {_RATE_LIMIT} searches per minute",
        )

    service = request.app.state.embed
    # Fetch extra candidates so filtered results still fill limit.
    candidates = await service.search(q, limit=limit * 2)

    # Second defense: verify status == "publish" in DB before returning.
    slugs = [r["slug"] for r in candidates]
    published: set[str] = set()
    if slugs:
        rows = await db.execute(
            select(Post.slug).where(Post.slug.in_(slugs), Post.status == "publish")
        )
        published = {row[0] for row in rows}

    items = [SearchResultItem(**r) for r in candidates if r["slug"] in published][:limit]
    return SearchResponse(items=items, total=len(items), query=q)
