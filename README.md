# rag-astro

Answers questions about recent astro-ph papers using only the papers themselves, with citations.
Built step by step as a study project: retrieval-augmented generation (RAG) from scratch,
without a framework first.

## Setup

    uv sync
    docker run -d --name pgvector -e POSTGRES_PASSWORD=postgres -p 5432:5432 pgvector/pgvector:pg17

Requires Python 3.12, uv, Docker and an Anthropic API key in `.env` (`ANTHROPIC_API_KEY=...`).

## How to get the data

    uv run ingest_arxiv.py

Downloads the 500 most recent abstracts from arXiv category astro-ph.GA and saves them to
`data/papers.json` (not committed). Takes about 30 seconds.

    uv run index.py

Splits each abstract into chunks of 800 characters (overlap 150), embeds them with
`BAAI/bge-small-en-v1.5` and stores 1352 chunks in Postgres, with a vector column and a
full-text column.
