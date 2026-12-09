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

## How it works

Two pipelines share one embedding model.

- **Indexing (offline):** arXiv API -> `papers.json` -> chunks with the title in front ->
  vector + keyword index in Postgres.
- **Answering (online):** question -> vector search and keyword search -> merged with
  Reciprocal Rank Fusion -> top 5 chunks -> prompt with numbered sources -> Claude -> answer with citations.

## How to ask a question

    uv run rag.py "your question"

Example:

    Q: What drives quenching of star formation in satellite galaxies?
    A: The sources don't establish a definitive driver of satellite quenching. They offer partial
       clues: the red fraction of satellite galaxies increases with host halo mass [2]; in the
       MATLAS sample, star-forming and quiescent satellites show no significant difference in
       local galaxy density [5]. The sources point to host halo mass as a correlate, but they
       don't identify the physical mechanism.
    Sources: 2611.37226v1 (Blue dwarf galaxies reveal the mass and environmental dependence...),
             2612.11140v1 (Dwarf galaxies in the MATLAS survey...)

## First observations

| Question | What retrieval did | What the answer did |
| --- | --- | --- |
| What drives quenching in satellite galaxies? | Found relevant papers (scores near 0.030: both searches agreed) | Answered with citations and said what the sources don't establish |
| Which surveys are used to study the circumgalactic medium? | Mostly wrong: the word "surveys" pulled unrelated survey papers; the one relevant paper ranked third | Noticed, and did not invent an answer |
| What is the best recipe for feijoada? | Nothing relevant exists (all scores near 0.016: the searches agreed on nothing) | Refused: "I don't know" |

The system always retrieves five chunks, relevant or not. What stops a made-up answer is the instruction
to answer only from the sources and to say "I don't know" otherwise.
