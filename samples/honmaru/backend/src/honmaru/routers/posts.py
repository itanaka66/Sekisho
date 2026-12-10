"""POST endpoints: list and single-post retrieval."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..db import get_db
from ..models import Post
from ..schemas import PostDetail, PostListItem, PostListResponse

router = APIRouter(prefix="/api/posts", tags=["posts"])


@router.get("", response_model=PostListResponse)
async def list_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PostListResponse:
    offset = (page - 1) * page_size

    total_result = await db.execute(
        select(func.count()).select_from(Post).where(Post.status == "publish")
    )
    total: int = total_result.scalar_one()

    result = await db.execute(
        select(Post)
        .where(Post.status == "publish")
        .options(selectinload(Post.author))
        .order_by(Post.published_at.desc().nulls_last())
        .offset(offset)
        .limit(page_size)
    )
    posts = list(result.scalars().all())

    return PostListResponse(
        items=[PostListItem.model_validate(p) for p in posts],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{slug}", response_model=PostDetail)
async def get_post(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PostDetail:
    result = await db.execute(
        select(Post)
        .where(Post.slug == slug, Post.status == "publish")
        .options(selectinload(Post.author))
    )
    post = result.scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return PostDetail.model_validate(post)
