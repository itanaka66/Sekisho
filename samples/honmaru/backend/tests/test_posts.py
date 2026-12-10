"""Integration tests for the posts API."""

import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from honmaru.models import Author, Post


@pytest_asyncio.fixture
async def sample_author(db: AsyncSession) -> AsyncGenerator[Author, None]:
    author = Author(login="testuser", display_name="Test User", email="test@example.com")
    db.add(author)
    await db.flush()
    yield author
    await db.delete(author)
    await db.commit()


@pytest_asyncio.fixture
async def sample_post(
    db: AsyncSession, sample_author: Author
) -> AsyncGenerator[Post, None]:
    post = Post(
        id=uuid.uuid4(),
        slug="hello-world",
        title="Hello World",
        body_html="<p>Hello</p>",
        author_id=sample_author.id,
        status="publish",
    )
    db.add(post)
    await db.flush()
    yield post
    await db.delete(post)
    await db.commit()


@pytest.mark.asyncio
async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_list_posts_empty(client: AsyncClient) -> None:
    response = await client.get("/api/posts")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["page"] == 1


@pytest.mark.asyncio
async def test_list_posts_returns_published(
    client: AsyncClient, sample_post: Post
) -> None:
    response = await client.get("/api/posts")
    assert response.status_code == 200
    slugs = [item["slug"] for item in response.json()["items"]]
    assert "hello-world" in slugs


@pytest.mark.asyncio
async def test_get_post_ok(client: AsyncClient, sample_post: Post) -> None:
    response = await client.get("/api/posts/hello-world")
    assert response.status_code == 200
    data = response.json()
    assert data["slug"] == "hello-world"
    assert data["title"] == "Hello World"
    assert data["body_html"] == "<p>Hello</p>"


@pytest.mark.asyncio
async def test_get_post_not_found(client: AsyncClient) -> None:
    response = await client.get("/api/posts/this-does-not-exist")
    assert response.status_code == 404
