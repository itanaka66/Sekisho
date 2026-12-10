"""Shared pytest fixtures for Honmaru integration tests."""

import os
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from honmaru.db import get_db
from honmaru.main import app
from honmaru.models import Base

TEST_DB_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://honmaru:honmaru@localhost:5432/honmaru_test",
)

_engine = create_async_engine(TEST_DB_URL)
_SessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    _engine, expire_on_commit=False
)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def create_tables() -> AsyncGenerator[None, None]:
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await _engine.dispose()


@pytest_asyncio.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    async with _SessionLocal() as session:
        yield session
        await session.rollback()


def _make_mock_embed() -> AsyncMock:
    """Return an AsyncMock that satisfies EmbedService's interface."""
    mock = AsyncMock()
    mock.setup = AsyncMock()
    mock.close = AsyncMock()
    mock.search = AsyncMock(return_value=[])
    mock.recommendations = AsyncMock(return_value=[])
    mock.index_post = AsyncMock()
    return mock


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    async def _override_db() -> AsyncGenerator[AsyncSession, None]:
        async with _SessionLocal() as session:
            yield session

    # Patch EmbedService so the lifespan never connects to Qdrant in tests.
    with patch("honmaru.main.EmbedService", return_value=_make_mock_embed()):
        app.dependency_overrides[get_db] = _override_db
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            yield ac
        app.dependency_overrides.clear()
