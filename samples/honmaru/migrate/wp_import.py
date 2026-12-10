#!/usr/bin/env python3
# Copyright 2026 Isamu Tanaka
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
"""Import a WordPress XML export into the Honmaru PostgreSQL database.

Usage:
    python wp_import.py <wp-export.xml>

Environment variables:
    DATABASE_URL — SQLAlchemy async URL (default: postgresql+asyncpg://honmaru:honmaru@localhost:5432/honmaru)
"""

import asyncio
import logging
import os
import sys
import uuid
import defusedxml.ElementTree as ET  # type: ignore[import-untyped]
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Adjust the path so this script can import honmaru models when run standalone.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend", "src"))

from honmaru.models import Author, Media, Post, PostMeta, PostTerm, Term  # noqa: E402

log = logging.getLogger(__name__)

# XML namespaces used by WordPress export format.
_NS = {
    "content": "http://purl.org/rss/1.0/modules/content/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "wp": "http://wordpress.org/export/1.2/",
}


# ---------------------------------------------------------------------------
# Parse helpers
# ---------------------------------------------------------------------------

def _text(el: ET.Element | None) -> str:
    if el is None or el.text is None:
        return ""
    return el.text.strip()


def _parse_date(s: str) -> datetime | None:
    for fmt in ("%Y-%m-%d %H:%M:%S", "%a, %d %b %Y %H:%M:%S %z"):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    return None


@dataclass
class WpAuthor:
    login: str
    display_name: str
    email: str


@dataclass
class WpPost:
    wp_post_id: int
    slug: str
    title: str
    body_html: str
    author_login: str
    published_at: datetime | None
    status: str
    post_type: str
    meta: list[tuple[str, str]] = field(default_factory=list)
    categories: list[tuple[str, str]] = field(default_factory=list)  # (taxonomy, slug)
    attachment_url: str = ""


def parse_export(path: str) -> tuple[list[WpAuthor], list[WpPost]]:
    tree = ET.parse(path)
    root = tree.getroot()
    channel = root.find("channel")
    if channel is None:
        raise ValueError("No <channel> element found in export XML")

    authors: list[WpAuthor] = []
    for a in channel.findall("wp:author", _NS):
        login = _text(a.find("wp:author_login", _NS))
        display = _text(a.find("wp:author_display_name", _NS))
        email = _text(a.find("wp:author_email", _NS))
        if login:
            authors.append(WpAuthor(login=login, display_name=display or login, email=email))

    posts: list[WpPost] = []
    for item in channel.findall("item"):
        post_type = _text(item.find("wp:post_type", _NS))
        if post_type not in ("post", "page", "attachment"):
            continue

        wp_id_text = _text(item.find("wp:post_id", _NS))
        if not wp_id_text.isdigit():
            continue

        slug = _text(item.find("wp:post_name", _NS))
        title = _text(item.find("title"))
        body = _text(item.find("content:encoded", _NS))
        author_login = _text(item.find("dc:creator", _NS))
        pub_date = _parse_date(_text(item.find("wp:post_date_gmt", _NS)))
        status = _text(item.find("wp:status", _NS)) or "publish"
        attachment_url = _text(item.find("wp:attachment_url", _NS))

        meta: list[tuple[str, str]] = []
        for m in item.findall("wp:postmeta", _NS):
            key = _text(m.find("wp:meta_key", _NS))
            val = _text(m.find("wp:meta_value", _NS))
            if key:
                meta.append((key, val))

        categories: list[tuple[str, str]] = []
        for cat in item.findall("category"):
            domain = cat.get("domain", "category")
            nicename = cat.get("nicename", "")
            if nicename:
                categories.append((domain, nicename))

        posts.append(
            WpPost(
                wp_post_id=int(wp_id_text),
                slug=slug or f"post-{wp_id_text}",
                title=title or "(untitled)",
                body_html=body,
                author_login=author_login,
                published_at=pub_date,
                status=status,
                post_type=post_type,
                meta=meta,
                categories=categories,
                attachment_url=attachment_url,
            )
        )

    return authors, posts


# ---------------------------------------------------------------------------
# Database import
# ---------------------------------------------------------------------------

async def _upsert_author(session: AsyncSession, wa: WpAuthor) -> Author:
    result = await session.execute(select(Author).where(Author.login == wa.login))
    existing = result.scalar_one_or_none()
    if existing:
        return existing
    author = Author(login=wa.login, display_name=wa.display_name, email=wa.email or None)
    session.add(author)
    await session.flush()
    return author


async def _upsert_term(session: AsyncSession, taxonomy: str, slug: str, name: str) -> Term:
    result = await session.execute(
        select(Term).where(Term.slug == slug, Term.taxonomy == taxonomy)
    )
    existing = result.scalar_one_or_none()
    if existing:
        return existing
    term = Term(slug=slug, name=name, taxonomy=taxonomy)
    session.add(term)
    await session.flush()
    return term


async def import_posts(
    session: AsyncSession,
    authors_map: dict[str, Author],
    posts: list[WpPost],
    terms_cache: dict[tuple[str, str], Term],
) -> int:
    imported = 0
    for wp in posts:
        # Skip if already imported (by wp_post_id).
        result = await session.execute(
            select(Post).where(Post.wp_post_id == wp.wp_post_id)
        )
        if result.scalar_one_or_none():
            log.debug("Skipping already-imported wp_post_id=%d", wp.wp_post_id)
            continue

        author = authors_map.get(wp.author_login)
        post = Post(
            id=uuid.uuid4(),
            slug=wp.slug,
            title=wp.title,
            body_html=wp.body_html,
            author_id=author.id if author else None,
            published_at=wp.published_at,
            status=wp.status,
            wp_post_id=wp.wp_post_id,
        )
        session.add(post)
        await session.flush()

        for key, value in wp.meta:
            session.add(PostMeta(post_id=post.id, key=key, value=value or None))

        for taxonomy, slug in wp.categories:
            cache_key = (taxonomy, slug)
            if cache_key not in terms_cache:
                terms_cache[cache_key] = await _upsert_term(session, taxonomy, slug, slug)
            term = terms_cache[cache_key]
            session.add(PostTerm(post_id=post.id, term_id=term.id))

        if wp.attachment_url:
            session.add(Media(post_id=post.id, url=wp.attachment_url))

        imported += 1

    return imported


async def run(xml_path: str) -> None:
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("Error: DATABASE_URL environment variable is not set", file=sys.stderr)
        sys.exit(1)
    engine = create_async_engine(db_url)
    session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
        engine, expire_on_commit=False
    )

    log.info("Parsing %s", xml_path)
    wp_authors, wp_posts = parse_export(xml_path)
    log.info("Found %d authors, %d posts/pages/attachments", len(wp_authors), len(wp_posts))

    async with session_factory() as session:
        async with session.begin():
            authors_map: dict[str, Author] = {}
            for wa in wp_authors:
                authors_map[wa.login] = await _upsert_author(session, wa)

            terms_cache: dict[tuple[str, str], Term] = {}
            imported = await import_posts(session, authors_map, wp_posts, terms_cache)

    await engine.dispose()
    log.info("Done — imported %d new posts", imported)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <wp-export.xml>", file=sys.stderr)
        sys.exit(1)
    asyncio.run(run(sys.argv[1]))


if __name__ == "__main__":
    main()
