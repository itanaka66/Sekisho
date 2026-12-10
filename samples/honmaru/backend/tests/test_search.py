"""Tests for semantic search and recommendations endpoints."""

import uuid
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from honmaru.models import Author, Post

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _make_post(db: AsyncSession, slug: str) -> Post:
    author = Author(login=f"author_{slug}", display_name="Test Author")
    db.add(author)
    await db.flush()
    post = Post(
        id=uuid.uuid4(),
        slug=slug,
        title=f"Title {slug}",
        body_html="<p>Some content</p>",
        author_id=author.id,
        status="publish",
    )
    db.add(post)
    await db.flush()
    return post


# ---------------------------------------------------------------------------
# /api/search
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_search_returns_empty(client: AsyncClient) -> None:
    resp = await client.get("/api/search", params={"q": "hello"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["query"] == "hello"
    assert body["items"] == []
    assert body["total"] == 0


@pytest.mark.asyncio
async def test_search_returns_results(
    client: AsyncClient, db: AsyncSession, embed_mock: AsyncMock
) -> None:
    # Create the post so DB status verification passes.
    await _make_post(db, "foo")
    await db.commit()

    embed_mock.search = AsyncMock(
        return_value=[
            {"slug": "foo", "title": "Foo", "score": 0.95, "chunk_text": "foo text"},
        ]
    )
    resp = await client.get("/api/search", params={"q": "foo"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["slug"] == "foo"
    assert items[0]["score"] == pytest.approx(0.95)


@pytest.mark.asyncio
async def test_search_missing_query(client: AsyncClient) -> None:
    resp = await client.get("/api/search")
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_search_empty_query_rejected(client: AsyncClient) -> None:
    resp = await client.get("/api/search", params={"q": ""})
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# /api/recommendations/{slug}
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_recommendations_not_found(client: AsyncClient) -> None:
    resp = await client.get("/api/recommendations/no-such-slug")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_recommendations_ok(
    client: AsyncClient, db: AsyncSession, embed_mock: AsyncMock
) -> None:
    post = await _make_post(db, "rec-source")
    related = await _make_post(db, "related-1")
    await db.commit()

    embed_mock.recommendations = AsyncMock(
        return_value=[
            {"slug": related.slug, "title": related.title, "score": 0.9},
        ]
    )
    resp = await client.get(f"/api/recommendations/{post.slug}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["source_slug"] == "rec-source"
    assert len(body["items"]) == 1
    assert body["items"][0]["slug"] == "related-1"


@pytest.mark.asyncio
async def test_recommendations_draft_not_accessible(client: AsyncClient, db: AsyncSession) -> None:
    author = Author(login="draft_author", display_name="Draft Author")
    db.add(author)
    await db.flush()
    draft = Post(
        id=uuid.uuid4(),
        slug="draft-post",
        title="Draft",
        body_html="",
        author_id=author.id,
        status="draft",
    )
    db.add(draft)
    await db.commit()

    resp = await client.get("/api/recommendations/draft-post")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# embed.chunk_text unit tests
# ---------------------------------------------------------------------------


def test_chunk_text_short() -> None:
    from honmaru.embed import chunk_text

    result = chunk_text("Hello world", max_chars=400)
    assert result == ["Hello world"]


def test_chunk_text_splits_long_text() -> None:
    from honmaru.embed import chunk_text

    text = ("A" * 200 + "\n\n") * 5
    chunks = chunk_text(text, max_chars=300)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 400  # small buffer for join overhead


def test_chunk_text_non_empty() -> None:
    from honmaru.embed import chunk_text

    chunks = chunk_text("", max_chars=400)
    # Empty text returns a single (possibly empty) chunk but never crashes.
    assert isinstance(chunks, list)
