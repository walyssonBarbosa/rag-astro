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

## 2026-12-09 — Hybrid search (vector + keyword), merged with RRF, top 5 to the prompt
**Options:** vector only / keyword only / both.
**Chose:** both, because vector search misses exact names and acronyms, and keyword search misses paraphrases.
**Why RRF and not adding the scores:** the two scores are on different scales; ranks are comparable.
**Why k = 5:** not measured yet.
**What I'd check later:** recall@5 for each search alone and together.

## 2026-12-09 — What the first three questions showed
1. **Duplicate papers in the top 5.** Two chunks of the same abstract can both be retrieved, so 5 chunks
   were only 3 papers. To check: keep one chunk per paper, or retrieve more and deduplicate.
2. **Chunks cut mid-sentence.** The model reported that a source was "cut off". To check: chunk size
   and overlap, or splitting on sentence boundaries.
3. **Generic words dominate keyword search.** With OR between terms, "surveys" matched many unrelated
   papers. To check: require more than one matching term, or give the keyword list less weight in RRF.
4. **RRF scores show agreement.** Near 0.030 = both searches ranked the chunk high; near 0.016 = only one
   did. When all five are near 0.016, the corpus probably has nothing relevant. Possible use: warn or
   refuse before calling the model.

