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
refusal is 15/15. The rubric does not define the case. Not changed yet: agreement
with reference labels is measured first, and a change becomes rubric v2.

## 2026-12-16 — Judge calibration
- Rubric v1: agreement 0.833, kappa -0.087 (30 answers; 2 rejected by the reference, 3 by
  the judge, none in common). Disagreements were all about inference, comments on the
  source and phrasing, which v1 does not define. The judge also changed its own verdict on
  one answer between two runs.
- Rubric v2 (direct inference counts as supported, statements about the sources are judged
  for truth, completing a cut-off sentence is unsupported, a partial refusal is a refusal):
  agreement 0.733, kappa 0.104. I predicted three rejections would become approvals; the
  judge rejected eight instead. The new rule about conclusions gave it more grounds to reject.
- Read the rejected claims. The judge was counting the generator's own caveats ("the sources
  do not establish this") as unsupported claims. In one case the judge was right and the
  reference wrong: the golden question states the paper's finding backwards and the answer
  inherited it. Label corrected; the question is to be fixed.
- Rubric v3 (grade only claims about the subject; ignore statements about the sources and
  the answer's caveats): agreement 0.800, kappa 0.302 on the 30.
- Stopped changing the rubric. A third revision would be fitting it to 30 labels.
- Added the 7 baseline answers the judge had rejected outside the sample (not blind). The
  reference rejected 6. On 37 answers, v3: agreement 0.811, kappa 0.538. Judge "grounded"
  confirmed in 23 of 25, judge "not grounded" in 7 of 12. The random 30 had too few
  negatives to show that most of the judge's rejections are sound.
- The judge changed its verdict on 2 of 37 answers between two runs with the same rubric.
- 5 of the 6 newly confirmed rejections are the model completing a sentence that the chunk
  cuts off. Cut chunks are the main cause of unsupported claims, not only of refusals.
- Cost of v3: it no longer flags a false statement about the sources.
- Side effect of v3, found when the baseline was judged again: wrong refusal went from 8 to
  12 of 60. The 8 are the same (5 retrieval misses, 3 abstracts cut in two). The other 4 are
  partial answers ("the sources give percentages, not counts", then the percentages) that
  the new definition of `refused` counts as refusals. Not changed: all runs are graded by
  the same rule. In the tables, wrong refusal under v3 includes partial answers.
- The reference labels are from an LLM, not from me. Kept as a known limit.
**Kept:** v3, as a somewhat strict judge for comparing runs. **Rules I'd keep:** a sample for
calibrating a judge needs enough negatives (30 random answers from a system that is mostly
right had 2), and read the judge's rejected claims before changing its rubric.

## 2026-12-16 — Known defects in the golden set
To fix together after the experiments, so the baseline is not re-run a third time:
- one question states a paper's finding backwards (virial ratio and surface density);
- one asks "how many" where the paper reports a fraction (dwarf galaxies in Fornax and Perseus).

## 2026-12-16 — Equal weights in the fusion make retrieval worse, and that is real

Paired bootstrap over 60 questions, hybrid (equal weights) against vector search alone:
recall@5 +0.067 [+0.017, +0.133], MRR +0.067 [+0.008, +0.143]. Both intervals exclude zero.

- It is real by a small margin: 4 questions, and the lower end of the interval is one question.
- The golden set favours vector search (questions were rewritten away from the abstracts'
  wording), so this does not show that keyword search is useless.
- Grounded did not move (-0.017 [-0.133, +0.100]), and it cannot show what changed, because
  a refusal counts as grounded. Added `refused` and `useful` to the comparison for that reason.
- Refusals fell from 12 to 6 of 60: -0.100 [-0.183, -0.033], real.
- Useful answers rose from 41 to 46: +0.083 [-0.050, +0.217], could be noise. Better
  retrieval turned refusals into answers, and not all of those answers are grounded. Finding
  the paper is not the whole problem; the cut chunks still are.

**Decision:** equal weights are not kept. Next: weight the vector list higher, then a reranker.
**Rule I'd keep:** compare runs graded by the same rubric, and name the reference first.
My first comparison used the v1-graded baseline and had the order reversed.

## 2026-12-16 — Noise floor: the baseline run twice
Same settings, two runs. The summaries were identical (grounded 0.867, refused 0.200) and
11 of 60 answers changed sides: 5 gained, 6 lost. `useful` was 41 and 40 of 60.

- Retrieval is identical, and so is `refused`: the same 12 questions both times.
- All 11 changes are a different verdict on an answer that was not refused. The noise is
  in the generator's wording and the judge's reading of borderline answers.
- Five of the eleven "gains" of vector-only over the baseline appear here too, with nothing
  changed. They were noise.
- Questions 4, 16, 28, 29, 36, 47, 51 and 59 changed sides in both comparisons: unstable.

**Rule for the experiments:** trust recall@5, MRR and refused first. For `useful`, a
difference has to clear about 6 questions each way and an interval that excludes zero.
When a result is close and matters, run it twice.

## 2026-12-16 — Experiment: the generator reads whole abstracts
**Hypothesis:** giving the generator the whole abstract of each retrieved paper will lower
wrong refusals from 12 to about 9 of 60 (the 3 where the right paper was retrieved and the
chunk stopped before the result) and remove most of the claims the model completed from a
chunk cut mid-word (5 of the 6 rejections confirmed in the calibration).
recall@5 and MRR will not move: the search is unchanged.
**What would change my mind:** the three questions refused with the right paper retrieved
are still refused, or `useful` goes down because longer sources invite more claims.
**Result:** two runs. Refusals fell from 12 to 7 of 60 in both, six of them the same
questions: -0.083 [-0.167, +0.000] and -0.083 [-0.150, -0.017]. Useful went from 41 to 46
and to 43: +0.083 [-0.017, +0.183] and +0.033 [-0.083, +0.150]. Retrieval identical.
- The three questions refused with the right paper retrieved were answered in both runs.
- Three partial answers became complete ones.
- No rejection comes from a chunk cut mid-sentence any more. The one that looks like it is
  an abstract corrupted in the source data.
- The rejections that remain are one-step inferences ("partly reflects", "mainly").
- The two full-context runs differ from each other in 17 answers; the two baseline runs
  differed in 11.
- Cost: the sources sent to the generator grow from about 4,900 to about 6,250 characters
  per question (1.28x), so roughly 1.28x the input tokens for the answer step, and the same
  for the judge. Estimated from the saved sources, not from the API's token counts.
**Conclusion:** kept, to be switched on with the other winners. It wins on refusals, a
metric that does not move between identical runs: 5 fewer refusals in 60 questions for
1.28x the input tokens. Whether answers are more often fully grounded is not established.
My hypothesis was right on refusals (I predicted 9, got 7) and unproven on the rest.
