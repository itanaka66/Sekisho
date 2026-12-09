# Copyright 2026 Isamu Tanaka
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0

"""Honmaru API — entry point (stub; implemented in M2)."""

from fastapi import FastAPI

app = FastAPI(title="Honmaru API", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


# TODO(M2): POST /import    — trigger WordPress XML import
# TODO(M2): GET  /api/posts — list posts
# TODO(M2): GET  /api/posts/{slug} — single post
# TODO(M3): GET  /api/search?q= — semantic search via pgvector
# TODO(M3): GET  /api/recommendations/{slug} — nearest-neighbour related posts
