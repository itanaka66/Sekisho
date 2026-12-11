"""POST endpoints: list and single-post retrieval."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..db import get_db
from ..models import Post, PostTerm, Term
from ..schemas import PostDetail, PostListItem, PostListResponse

router = APIRouter(prefix="/api/posts", tags=["posts"])


@router.get("", response_model=PostListResponse)
async def list_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    taxonomy: Annotated[str | None, Query(max_length=50)] = None,
    term: Annotated[str | None, Query(max_length=255)] = None,
) -> PostListResponse:
    offset = (page - 1) * page_size

    if taxonomy and term:
        # Subquery: IDs of posts that belong to the given taxonomy slug.
        term_subq = (
            select(PostTerm.post_id)
            .join(Term, PostTerm.term_id == Term.id)
            .where(Term.taxonomy == taxonomy, Term.slug == term)
            .scalar_subquery()
        )
        base_filter = [Post.status == "publish", Post.id.in_(term_subq)]
    else:
        base_filter = [Post.status == "publish"]

    total_result = await db.execute(select(func.count()).select_from(Post).where(*base_filter))
    total: int = total_result.scalar_one()

    result = await db.execute(
        select(Post)
        .where(*base_filter)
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
