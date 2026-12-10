"""Embedding service: chunk posts, generate vectors, upsert to Qdrant."""

import asyncio
import hashlib
import re
import uuid
from typing import Any

import httpx
from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from .models import Post
from .settings import Settings

COLLECTION = "honmaru_posts"
_CHUNK_CHARS = 400  # target size per chunk (characters of plain text)
_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")


# ---------------------------------------------------------------------------
# HTML → plain-text chunking
# ---------------------------------------------------------------------------

def _strip_html(html: str) -> str:
    text = _TAG_RE.sub(" ", html)
    return _SPACE_RE.sub(" ", text).strip()


def chunk_text(text: str, max_chars: int = _CHUNK_CHARS) -> list[str]:
    """Split plain text into overlapping chunks of at most max_chars."""
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 1 <= max_chars:
            current = (current + " " + para).strip()
        else:
            if current:
                chunks.append(current)
            # paragraph itself may be longer than max_chars; split by sentence
            if len(para) > max_chars:
                sentences = re.split(r"(?<=[。.!?])\s*", para)
                current = ""
                for sent in sentences:
                    if len(current) + len(sent) + 1 <= max_chars:
                        current = (current + " " + sent).strip()
                    else:
                        if current:
                            chunks.append(current)
                        current = sent[:max_chars]
            else:
                current = para
    if current:
        chunks.append(current)
    return chunks or [text[:max_chars]]


# ---------------------------------------------------------------------------
# Embedding providers
# ---------------------------------------------------------------------------

async def _embed_openai(text: str, settings: Settings) -> list[float]:
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    resp = await client.embeddings.create(
        model=settings.openai_embedding_model,
        input=text,
    )
    return resp.data[0].embedding


async def _embed_ollama(text: str, settings: Settings) -> list[float]:
    async with httpx.AsyncClient() as hc:
        r = await hc.post(
            f"{settings.ollama_base_url}/api/embeddings",
            json={"model": settings.ollama_embedding_model, "prompt": text},
            timeout=30.0,
        )
        r.raise_for_status()
        return r.json()["embedding"]


async def _embed(text: str, settings: Settings) -> list[float]:
    if settings.embedding_provider == "ollama":
        return await _embed_ollama(text, settings)
    return await _embed_openai(text, settings)


# ---------------------------------------------------------------------------
# EmbedService
# ---------------------------------------------------------------------------

class EmbedService:
    """Thin wrapper around Qdrant + embedding provider."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._qdrant = AsyncQdrantClient(url=settings.qdrant_url)
        # Limit concurrent embedding API calls to avoid rate-limit errors.
        self._sem = asyncio.Semaphore(3)

    async def setup(self) -> None:
        """Create the Qdrant collection if it does not exist."""
        existing = {c.name for c in (await self._qdrant.get_collections()).collections}
        if COLLECTION not in existing:
            await self._qdrant.create_collection(
                collection_name=COLLECTION,
                vectors_config=VectorParams(
                    size=self._settings.embedding_dimensions,
                    distance=Distance.COSINE,
                ),
            )

    async def close(self) -> None:
        await self._qdrant.close()

    async def delete_post(self, post_id: uuid.UUID) -> None:
        """Remove all Qdrant points for a post (call when a post transitions to non-publish)."""
        await self._qdrant.delete(
            collection_name=COLLECTION,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="post_id",
                        match=MatchValue(value=str(post_id)),
                    )
                ]
            ),
        )

    async def indexed_post_ids(self) -> set[str]:
        """Return the set of post_id strings currently indexed in Qdrant."""
        indexed: set[str] = set()
        offset = None
        while True:
            points, next_offset = await self._qdrant.scroll(
                collection_name=COLLECTION,
                with_payload=["post_id"],
                limit=100,
                offset=offset,
            )
            for p in points:
                if p.payload and "post_id" in p.payload:
                    indexed.add(str(p.payload["post_id"]))
            if next_offset is None:
                break
            offset = next_offset
        return indexed

    async def index_post(self, post: Post) -> None:
        """Generate embeddings for all chunks of post.body_html and upsert. No-op for non-published posts."""
        if post.status != "publish":
            return
        plain = _strip_html(post.body_html or "")
        chunks = chunk_text(plain)
        points: list[PointStruct] = []
        for idx, chunk in enumerate(chunks):
            async with self._sem:
                vector = await _embed(chunk, self._settings)
            # Deterministic point ID: SHA-256(post_id + chunk_index) → UUID
            raw = hashlib.sha256(
                f"{post.id}:{idx}".encode()
            ).digest()[:16]
            point_id = str(uuid.UUID(bytes=raw))
            points.append(
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={
                        "post_id": str(post.id),
                        "slug": post.slug,
                        "title": post.title,
                        "chunk_index": idx,
                        "chunk_text": chunk,
                    },
                )
            )
        if points:
            await self._qdrant.upsert(collection_name=COLLECTION, points=points)

    async def search(
        self,
        query: str,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Semantic search: returns list of {slug, title, score, chunk_text}."""
        async with self._sem:
            vec = await _embed(query, self._settings)
        hits = await self._qdrant.query_points(
            collection_name=COLLECTION,
            query=vec,
            limit=limit,
        )
        # Deduplicate by post slug, keeping highest score per post.
        seen: dict[str, dict[str, Any]] = {}
        for hit in hits.points:
            payload = hit.payload or {}
            slug = str(payload.get("slug", ""))
            score = float(hit.score)
            if slug not in seen or score > seen[slug]["score"]:
                seen[slug] = {
                    "slug": slug,
                    "title": str(payload.get("title", "")),
                    "score": score,
                    "chunk_text": str(payload.get("chunk_text", "")),
                }
        return list(seen.values())

    async def recommendations(
        self,
        post_id: uuid.UUID,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Return posts similar to post_id via kNN on the first chunk's vector."""
        # Find point IDs for this post.
        raw = hashlib.sha256(f"{post_id}:0".encode()).digest()[:16]
        anchor_id = str(uuid.UUID(bytes=raw))
        result = await self._qdrant.query_points(
            collection_name=COLLECTION,
            query=anchor_id,       # query by existing point ID
            limit=limit + 1,       # exclude the post itself
            with_payload=True,
        )

        post_id_str = str(post_id)
        seen: dict[str, dict[str, Any]] = {}
        for hit in result.points:
            payload = hit.payload or {}
            if payload.get("post_id") == post_id_str:
                continue  # skip self
            slug = str(payload.get("slug", ""))
            score = float(hit.score)
            if slug not in seen or score > seen[slug]["score"]:
                seen[slug] = {
                    "slug": slug,
                    "title": str(payload.get("title", "")),
                    "score": score,
                }
            if len(seen) >= limit:
                break
        return list(seen.values())
