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
    # Fetch extra candidates so filtered results still fill limit.
    recs = await service.recommendations(post.id, limit=limit * 2)

    # Second defense: verify returned slugs are published in DB.
    rec_slugs = [r["slug"] for r in recs]
    published: set[str] = set()
    if rec_slugs:
        rows = await db.execute(
            select(Post.slug).where(Post.slug.in_(rec_slugs), Post.status == "publish")
        )
        published = {row[0] for row in rows}

    items = [RecommendationItem(**r) for r in recs if r["slug"] in published][:limit]
    return RecommendationsResponse(items=items, source_slug=slug)
