# Copyright 2026 Isamu Tanaka
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0

"""Honmaru API — application entry point."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import engine
from .embed import EmbedService
from .routers.posts import router as posts_router
from .routers.recommendations import router as recommendations_router
from .routers.search import router as search_router
from .routers.terms import router as terms_router
from .settings import settings


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    # Verify database connectivity.
    async with engine.connect():
        pass

    # Initialise embedding service and ensure Qdrant collection exists.
    embed = EmbedService(settings)
    await embed.setup()
    application.state.embed = embed

    yield

    await embed.close()
    await engine.dispose()


app = FastAPI(title="Honmaru API", version="0.1.0", lifespan=lifespan)

app.include_router(posts_router)
app.include_router(search_router)
app.include_router(recommendations_router)
app.include_router(terms_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
