"""Recommendations endpoint: GET /api/recommendations/{slug}"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_db
from ..models import Post
from ..schemas import RecommendationItem, RecommendationsResponse

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.get("/{slug}", response_model=RecommendationsResponse)
async def recommendations(
    slug: str,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
) -> RecommendationsResponse:
    result = await db.execute(
        select(Post).where(Post.slug == slug, Post.status == "publish")
    )
    post = result.scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    service = request.app.state.embed
    recs = await service.recommendations(post.id, limit=limit)
    return RecommendationsResponse(
        items=[RecommendationItem(**r) for r in recs],
        source_slug=slug,
    )
