"""Integration tests for the terms and taxonomy-filtered posts API."""

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from honmaru.models import Author, Post, PostTerm, Term


@pytest_asyncio.fixture
async def category_term(db: AsyncSession) -> Term:
    term = Term(slug="python", name="Python", taxonomy="category")
    db.add(term)
    await db.commit()
    return term


@pytest_asyncio.fixture
async def draft_post(db: AsyncSession, category_term: Term) -> Post:
    author = Author(login="draftauthor2", display_name="Draft")
    db.add(author)
    await db.flush()

    draft = Post(
        id=uuid.uuid4(),
        slug="draft-python",
        title="Draft",
        body_html="",
        author_id=author.id,
        status="draft",
    )
    db.add(draft)
    await db.flush()
    db.add(PostTerm(post_id=draft.id, term_id=category_term.id))
    await db.commit()
    return draft


@pytest_asyncio.fixture
async def tagged_post(db: AsyncSession, category_term: Term) -> Post:
    author = Author(login="termauthor", display_name="Term Author")
    db.add(author)
    await db.flush()

    post = Post(
        id=uuid.uuid4(),
        slug="python-intro",
        title="Python Intro",
        body_html="<p>Intro</p>",
        author_id=author.id,
        status="publish",
    )
    db.add(post)
    await db.flush()

    db.add(PostTerm(post_id=post.id, term_id=category_term.id))
    await db.commit()
    return post


@pytest.mark.asyncio
async def test_list_terms_returns_term(client: AsyncClient, category_term: Term) -> None:
    resp = await client.get("/api/terms", params={"taxonomy": "category"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["taxonomy"] == "category"
    slugs = [t["slug"] for t in data["items"]]
    assert "python" in slugs


@pytest.mark.asyncio
async def test_list_terms_empty_taxonomy(client: AsyncClient) -> None:
    resp = await client.get("/api/terms", params={"taxonomy": "tag"})
    assert resp.status_code == 200
    assert resp.json()["items"] == []


@pytest.mark.asyncio
async def test_list_terms_missing_param(client: AsyncClient) -> None:
    resp = await client.get("/api/terms")
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_posts_filtered_by_term(client: AsyncClient, tagged_post: Post) -> None:
    resp = await client.get("/api/posts", params={"taxonomy": "category", "term": "python"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    slugs = [p["slug"] for p in data["items"]]
    assert "python-intro" in slugs


@pytest.mark.asyncio
async def test_posts_filtered_excludes_other_terms(client: AsyncClient, tagged_post: Post) -> None:
    resp = await client.get("/api/posts", params={"taxonomy": "category", "term": "other"})
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


@pytest.mark.asyncio
async def test_posts_filtered_excludes_draft(client: AsyncClient, draft_post: Post) -> None:
    resp = await client.get("/api/posts", params={"taxonomy": "category", "term": "python"})
    slugs = [p["slug"] for p in resp.json()["items"]]
    assert "draft-python" not in slugs
