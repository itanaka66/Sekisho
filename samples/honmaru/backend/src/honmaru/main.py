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
from .routers.posts import router as posts_router


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    # Verify database connectivity on startup.
    async with engine.connect():
        pass
    yield
    await engine.dispose()


app = FastAPI(title="Honmaru API", version="0.1.0", lifespan=lifespan)

app.include_router(posts_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
