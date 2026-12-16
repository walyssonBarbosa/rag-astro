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
1. **Duplicate papers in the top 5.** Two chunks of the same abstract can both be retrieved, so 5 chunks were only 3 papers. To check: keep one chunk per paper, or retrieve more and deduplicate.
2. **Chunks cut mid-sentence.** The model reported that a source was "cut off". To check: chunk size and overlap, or splitting on sentence boundaries. Checked by hand on 2612.11140v1: the sentence that qualifies the finding ("However, all satellites in the densest local environments lack Hα emission") was in the part the model never saw, so the answer was accurate but missed the caveat.
3. **Generic words dominate keyword search.** With OR between terms, "surveys" matched many unrelated papers. To check: require more than one matching term, or give the keyword list less weight in RRF.
4. **RRF scores show agreement.** Near 0.030 = both searches ranked the chunk high; near 0.016 = only one did. When all five are near 0.016, the corpus probably has nothing relevant. Possible use: warn or refuse before calling the model.

## 2026-12-10 — Hand-written RAG vs LlamaIndex

| | rag.py | rag_llamaindex.py |
| --- | --- | --- |
| Lines of code | 89 | 37 |
| Chunking (size, overlap, who decides) | 800 characters, overlap 150 (I decide, in index_papers.py) | Default splitter, 1024 tokens with overlap 200, so each abstract is one node (LlamaIndex decides) |
| Query prefix for bge (who adds it) | Me, QUERY_PREFIX in rag.py | LlamaIndex, automatically for bge models (slightly different wording) |
| How the two searches are merged | RRF in my code; only ranks survive (scores 0.016 to 0.033) | Inside PGVectorStore hybrid mode; two lists joined, cosine scores (0.50 to 0.92) and keyword scores (0.02 to 0.07) on different scales |
| The prompt sent to the model (can I see it? where?) | Yes, in rag.py | Only with engine.get_prompts(); it restricts the answer to the context |
| Citations in the answer | Yes, [n] on every claim | None |
| Same top source in how many of 5 questions | 3 of 5 (7 of 10 over all ten) | |

What the framework gave me for free: whole abstracts as context, so two answers
(COLIBRE, MATLAS) were complete where my cut chunks were not; cosine scores that
separate in-corpus questions (top 0.81 to 0.92) from the feijoada question (0.50).
What became harder to see or change: the prompt and the merge of the two searches
are hidden; no citations, so a claim can't be traced to a paper.
When I would use each: hand-written when I need citations and control over the
prompt and the ranking; the framework for a fast first version or many document types.

Known failure: question 9 (gas clouds and stellar orbits). rag.py did not retrieve
2611.40401v1 and answered "I don't know"; LlamaIndex ranked it second and answered
correctly. Retrieval failure, to investigate next.

Seen again: with whole-abstract chunks the same failure hit question 6 (COLIBRE): top
vector result, absent from the keyword candidates, dropped by the fusion.

Question numbers refer to eval/questions.md.

## 2026-12-10 — Question 9: the right paper was not retrieved

Observed: rag.py answered "I don't know"; 2611.40401v1 was not among the five sources.
Cause: RRF dropped a result that only the vector search ranked high. The paper was
rank 1 in vector search (1/61 ≈ 0.0164) and absent from keyword search, so it lost
to chunks that appeared in both lists (0.0286 to 0.0323). The question paraphrases
the abstract and shares no key terms with it.
Options: weight the vector list higher in the fusion / always keep the top vector
results / rerank the fused candidates with a cross-encoder.
Decision: not fixed in the baseline. It becomes a golden-set case, so that each
option can be measured instead of guessed.

Seen again: with whole-abstract chunks the same failure hit question 6 (COLIBRE): top
vector result, absent from the keyword candidates, dropped by the fusion.

## 2026-12-10 — Hybrid search did not beat vector search on the first ten questions

Observed: right paper in the top 5 for 8 of 8 answerable questions with vector
search, 6 of 8 with keyword search, 7 of 8 with hybrid.
Options: keep hybrid / switch to vector only / weight the vector list in the fusion.
Chose: keep hybrid for now. Ten questions, most of them paraphrases written by me,
favour vector search and are too few to decide.
What I'd check later: vector only against hybrid on the golden set, with a
confidence interval on the difference.

## 2026-12-11 — The scripts became a package, with all settings in config.py
**Why a package:** evaluation code and tests now import `retrieve`; loose scripts only import each other when run from the right folder.
**Why config.py:** every experiment changes one setting; with all of them in one file, each run records exactly what it used. The fusion weights live there too, set to (1.0, 1.0), which reproduces the baseline scores exactly.
**What it costs:** commands are longer (`python -m rag_astro.rag`).

## 2026-12-14 — What was wrong with the LLM's draft questions
1. They reused the abstract's words (70% of each question on average), so keyword search alone
   ranked the right paper first for 51 of 52. After rewriting: 40 of 52.
2. 24 of 80 had a competing paper or a crowded topic (66 papers mention Gaia DR4).
3. They were long, with several questions in one (28 words on average; 21 after rewriting).
**What I did:** dropped 28 and rewrote 52, with an LLM assistant and a similarity check against the corpus.
**Known bias:** dropping every draft with a near neighbour favours unique topics, so retrieval may look better than on crowded ones.

## 2026-12-15 — Equal-weight fusion loses to vector search alone

On the 60 answerable questions, hybrid search (RRF, equal weights) scored
recall@5 0.917 and MRR 0.883; vector search alone scored 0.983 and 0.950.

Of the 5 questions hybrid missed in the top 5, vector search alone had the
right paper at rank 1 in three and at rank 2 in one.

Both missed the fifth: the question describes cosmic chronometers without
naming them ("passive galaxies whose ages are used to measure the expansion
rate"), and vector search ranked six papers about machine learning on galaxy
images above the right one, which came 7th. It is inside the top 20, so it
is a test case for a reranker.

**Cause.** Keyword search joins the question's terms with OR. Questions
written in common domain vocabulary ("galaxy", "stars", "mass") match most of
the corpus, so the keyword list fills with unrelated chunks. With equal
weights, a chunk at rank 10 in both lists (2/70 = 0.029) outranks a chunk at
rank 1 in one list only (1/61 = 0.016).

**Caveat.** 52 of the 60 questions were rewritten to avoid the abstract's
wording, which works against keyword search. Queries that quote a paper's
exact terms would favour it more than this set shows.

**Not decided yet.** The difference is 4 questions out of 60; a paired
comparison will say whether it is larger than noise. Next: a higher weight
for the vector list, and a reranker on the top 20.

## 2026-12-16 — Judge rubric v1
   You grade answers from a RAG system.
   List every factual claim in ANSWER that SOURCES do not support (unsupported_claims).
   grounded = true only if that list is empty.
   refused = true if the answer says it does not know.
**Why evidence before verdict:** the judge lists unsupported claims first, so the verdict follows from them.
**Why a stronger model than the generator:** the same model would share its own blind spots.

## 2026-12-16 — What the first judged run showed

Baseline (hybrid, chunk 800, k=5), 60 answerable and 15 unanswerable questions:
grounded 0.817, wrong refusal 0.133, correct refusal 0.933.

**Refusals count as grounded.** A refusal has no claim to reject. Answered and
grounded is 42/60 = 0.70; I report both numbers.

**Chunks of 800 characters cut abstracts in two, and it costs answers.**
- 3 wrong refusals: the right paper was retrieved, but only its first chunk,
  which states the question. The result is in the second chunk.
- 2 unsupported claims: the chunk ended mid-word ("where acc", "S/N_") and the
  model completed the sentence.
Abstracts are short. Next experiment: search by chunk, then give the generator
the whole abstract of each retrieved paper.

**The other 5 wrong refusals are retrieval misses** (see the entry on fusion).
With no relevant source the model refused, which is the intended behaviour.

**Real unsupported claims** are mostly overstatement: "shown" where the source
says "could be explained", or the wrong cause named. About 5 of the 11.

**The judge's `refused` field misses partial refusals.** One unanswerable
question was answered with "the sources don't explain this", followed by what
the sources did contain; it was not counted as refused. By my reading correct
refusal is 15/15. The rubric does not define the case. Not changed yet: I
measure agreement with my own labels first, and a change becomes rubric v2.
