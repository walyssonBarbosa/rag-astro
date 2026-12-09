# rag-astro

Answers questions about recent astro-ph papers using only the papers themselves, with citations.
Built step by step as a study project: retrieval-augmented generation (RAG) from scratch,
without a framework first.

## Setup

    uv sync
    docker run -d --name pgvector -e POSTGRES_PASSWORD=postgres -p 5432:5432 pgvector/pgvector:pg17

Requires Python 3.12, uv, Docker and an Anthropic API key in `.env` (`ANTHROPIC_API_KEY=...`).
