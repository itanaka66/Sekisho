"""Pydantic response schemas for the Honmaru API."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class AuthorOut(BaseModel):
    id: int
    login: str
    display_name: str

    model_config = {"from_attributes": True}


class TermOut(BaseModel):
    id: int
    slug: str
    name: str
    taxonomy: str

    model_config = {"from_attributes": True}


class PostListItem(BaseModel):
    id: uuid.UUID
    slug: str
    title: str
    published_at: datetime | None
    status: str
    author: AuthorOut | None

    model_config = {"from_attributes": True}


class PostDetail(PostListItem):
    body_html: str


class PostListResponse(BaseModel):
    items: list[PostListItem]
    total: int
    page: int
    page_size: int


class SearchResultItem(BaseModel):
    slug: str
    title: str
    score: float
    chunk_text: str


class SearchResponse(BaseModel):
    items: list[SearchResultItem]
    total: int
    query: str


class TermListResponse(BaseModel):
    items: list[TermOut]
    taxonomy: str


class RecommendationItem(BaseModel):
    slug: str
    title: str
    score: float


class RecommendationsResponse(BaseModel):
    items: list[RecommendationItem]
    source_slug: str
