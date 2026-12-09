# Honmaru — WordPress Migration Scripts

This directory contains the tools to import a WordPress XML export into Honmaru.

## Usage

```bash
# Install dependencies (from samples/honmaru/backend)
cd ../backend && uv pip install -e ".[dev]" --system

# Run the import
python wp_import.py \
  --xml /path/to/wp-export.xml \
  --pg-dsn postgresql://honmaru:password@localhost:5432/honmaru \
  --qdrant-url http://localhost:6333 \
  --embedding-provider openai   # or: ollama
```

## What it does

1. Parses the WordPress XML export (posts, pages, categories, tags, authors, media)
2. Inserts structured data into PostgreSQL
3. Splits each post body into 512-token chunks with 64-token overlap
4. Calls the embedding API for each chunk
5. Upserts vectors into the Qdrant collection `honmaru_posts`

## Implementation status

- [ ] `wp_import.py` — main entry point (target: M2)
- [ ] `wp_parser.py` — WordPress XML parser (target: M2)
- [ ] `embedder.py` — embedding API abstraction (target: M3)
- [ ] `qdrant_writer.py` — Qdrant upsert helpers (target: M3)
