# Decisions

## 2026-12-09 — Postgres with pgvector instead of a dedicated vector database
**Options:** pgvector / a vector database such as Qdrant or Pinecone / an in-memory index such as FAISS.
**Chose:** pgvector, because 500 papers don't need anything bigger.
**What I'd check later:** at what number of chunks search gets too slow without an index.

## 2026-12-09 — Abstracts only, saved raw before any processing
**Options:** abstracts / full text from the PDFs.
**Chose:** abstracts, because full text needs PDF parsing, which is a separate problem.
**Why a raw file:** so I can re-chunk and re-embed without calling the arXiv API again.
**What I'd check later:** whether full text improves answers to questions about methods.

## 2026-12-09 — Chunk size 800 with overlap 150, title in front of every chunk
**Options:** one chunk per abstract / 800 characters / 400 characters.
**Chose:** 800, because abstracts are 1,000–1,500 characters, so this gives 2–3 chunks each.
**Why the title prefix:** a chunk from the middle of an abstract doesn't say which paper it is about.
**What I'd check later:** recall with 400 and with whole abstracts.
