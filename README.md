# rag-astro

Answers questions about recent astro-ph papers using only the papers themselves, with citations.
Built step by step as a study project: retrieval-augmented generation (RAG) from scratch,
without a framework first.

## Setup

    uv sync
    docker run -d --name pgvector -e POSTGRES_PASSWORD=postgres -p 5432:5432 pgvector/pgvector:pg17

Requires Python 3.12, uv, Docker and an Anthropic API key in `.env` (`ANTHROPIC_API_KEY=...`).

## How to get the data

The corpus is frozen in `eval/papers.json`: 500 abstracts from arXiv category astro-ph.GA,
downloaded in December 2026. Every number in this README was measured on it, so build the
index from that file:

    uv run -m rag_astro.index

Splits each abstract into chunks of 800 characters (overlap 150), embeds them with
`BAAI/bge-small-en-v1.5` and stores 1352 chunks in Postgres, with a vector column and a
full-text column.

`uv run -m rag_astro.ingest_arxiv` downloads the 500 most recent abstracts into
`data/papers.json` (not committed). Use it only to start a new corpus: the golden set
refers to the papers in the frozen file.

## How it works

Two pipelines share one embedding model.

- **Indexing (offline):** arXiv API -> `papers.json` -> chunks with the title in front ->
  vector + keyword index in Postgres.
- **Answering (online):** question -> vector search and keyword search -> merged with
  Reciprocal Rank Fusion -> top 5 chunks -> prompt with numbered sources -> Claude -> answer with citations.

## How to ask a question

    uv run -m rag_astro.rag "your question"

Example:

    Q: What drives quenching of star formation in satellite galaxies?
    A: The sources don't establish a definitive driver of satellite quenching. They offer partial
       clues: the red fraction of satellite galaxies increases with host halo mass [2]; in the
       MATLAS sample, star-forming and quiescent satellites show no significant difference in
       local galaxy density [5]. The sources point to host halo mass as a correlate, but they
       don't identify the physical mechanism.
    Sources: 2611.37226v1 (Blue dwarf galaxies reveal the mass and environmental dependence...),
             2612.11140v1 (Dwarf galaxies in the MATLAS survey...)

    Note: the answer is faithful to the chunk the model received, but that chunk ended mid-abstract.
    The full abstract of 2612.11140v1 adds that all satellites in the densest local environments
    lack Hα emission, which may indicate more efficient quenching. The model flagged that the
    source was cut off.

## First observations

| Question | What retrieval did | What the answer did |
| --- | --- | --- |
| What drives quenching in satellite galaxies? | Found relevant papers (scores near 0.030: both searches agreed) | Answered with citations and said what the sources don't establish |
| Which surveys are used to study the circumgalactic medium? | Mostly wrong: the word "surveys" pulled unrelated survey papers; the one relevant paper ranked third | Noticed, and did not invent an answer |
| What is the best recipe for feijoada? | Nothing relevant exists (all scores near 0.016: the searches agreed on nothing) | Refused: "I don't know" |

The system always retrieves five chunks, relevant or not. What stops a made-up answer is the instruction
to answer only from the sources and to say "I don't know" otherwise.

## Test questions

The ten questions used to check the system by hand are in
[eval/questions.md](eval/questions.md). Two of them have no answer in the
corpus on purpose, to check that the system says "I don't know".

## Two implementations

`rag.py` is written by hand; `rag_llamaindex.py` does the same with LlamaIndex.
On the ten questions they returned the same top source in 7 of 10. The hand-written
version cites every claim; the framework version sends whole abstracts and gave
more complete answers in 3 of the 8 answerable questions. Full comparison in [DECISIONS.md](DECISIONS.md).

Run the framework version:

    uv run -m rag_astro.rag_llamaindex build
    uv run -m rag_astro.rag_llamaindex "your question"

## First results

Ten questions checked by hand (`eval/questions.md`): 6 handled correctly (4 answered,
2 refused because the corpus has no answer), 3 answered partly and 1 not answered.
Of the 8 answerable questions, vector search alone found the right paper in 8;
keyword search alone in 6; hybrid in 7.
The one failure (question 9) was a retrieval failure: the paper was the top vector
result, keyword search did not return it, and rank fusion dropped it.
On this small set keyword search never found a paper that vector search missed.
Three answers were incomplete because a chunk was cut mid-sentence, which is the reason
to test chunk size once there is a golden set.

To see what each search returns for a question, side by side:

    uv run python -m rag_astro.compare_search "your question"

## Experiments

- Changed the number of passages sent to the model from 5 to 1.

Result: the broad question (quenching in satellites) went from a partial answer built from three papers to "the sources don't answer this", because the single top passage was about a different population. The specific question (Merian) kept its main answer but lost the precision, completeness and purity numbers, which came from a second chunk of the same paper. I think this happened because broad questions need several sources, and with 800-character chunks one passage is only part of an abstract.

- Changed the number of passages sent to the model from 5 to 20.

Result: both answers became more complete. The quenching answer gained three findings (densest environments, mass-structure-environment, filaments), all from passages ranked 9 to 17 with single-list RRF scores (0.014 to 0.016). The Merian answer gained the performance numbers and the final sample size. Cost: about four times the input tokens, and for Merian about 13 of the 20 passages were unrelated. I think this happened because RRF ranks passages found by only one search below passages found by both, so relevant vector-only results sit outside the top 5; k=20 reaches them at the price of more noise.

- Changed the bge query prefix from the recommended instruction to an empty string.

Result: in vector search the top two results were identical for both questions; one paper left the top 5 in each (positions 3 to 5), replaced by another chunk of a paper already there. The hybrid top 5 kept the same papers. This matches the model card: v1.5 was improved for retrieval without the instruction, with only a slight loss, and the instruction is still recommended for short queries. Two questions are not a measurement; worth repeating on the golden set with short queries.

- Changed the system prompt by removing "If the sources do not contain the answer, say you don't know".

Result: both out-of-corpus questions (feijoada, Planck 2018) were still refused. For Planck the model listed what the sources say about the Hubble constant and gave no value from memory. I think this happened because "Answer only from the numbered sources" already restricts the model; the explicit rule was redundant for this model on these two questions. I would keep it anyway: it is cheap and protects against a model change.

- Changed the system prompt to "Answer the question. Cite the numbered sources like [1]." (no restriction to the sources).

Result: for the Planck 2018 question the model first said the sources don't cover it, then gave H0 ≈ 67.4 ± 0.5 km/s/Mpc "from general knowledge", with no false citation and a note to verify it. I think this happened because nothing in the prompt limited the answer to the sources any more. The restriction "only from the numbered sources" is the line that keeps every claim traceable to the corpus; the labelling of outside knowledge was the model's choice, not something the system guarantees.

- Changed the chunk size from 800 characters (overlap 150) to whole abstracts (500 chunks, one per paper).

Result: the MATLAS answer became complete, including the caveat about the densest environments. The COLIBRE answer broke: 2612.01994v1 left the top 5 and the model said no source mentions COLIBRE. Question 9 was unchanged. I think this happened because, with longer texts, keyword search ranked abstracts full of common words ("galaxies", "mass", "cluster") above the one with the exact name, so the paper fell out of the 20 keyword candidates and rank fusion dropped it, although it was still the top vector result. One change fixed one question and broke another, so two questions cannot decide the chunk size.

- Changed the chunk size from 800 characters (overlap 150) to 200 (overlap 40): 5,055 chunks, about ten per paper.

Result: retrieval improved (for COLIBRE the right paper filled the vector top 5 and keyword search found it at ranks 2 and 5), but the MATLAS answer got worse: all five sources were pieces of the right paper and still covered less than half the abstract, so gas distribution, kinematics and the environment result were missing. I think this happened because a chunk is both the unit of search (small is more precise, and the title prefix weighs more) and the unit of context (large is more complete). No single size wins both; searching small chunks and sending the whole abstract would separate the two roles.


What the experiments say together: the weakest part of the baseline is the rank fusion,
which twice dropped the top vector result because keyword search did not return it.
Chunk size trades search precision against answer completeness. The restriction to the
sources is what keeps answers grounded. None of this is decided on two questions; each
is an experiment for the golden set.

## Evaluation

### Golden set
`eval/golden.jsonl` has 60 answerable and 15 unanswerable questions.
An LLM drafted 80 questions from random abstracts. I reviewed them with an LLM assistant:
each draft was compared against all 500 abstracts to find competing papers, 28 were dropped,
and the 52 kept were rewritten in different words. Eight more come from `eval/questions.md`.
The unanswerable questions are about other fields, results outside the corpus and false premises.
The corpus is frozen in `eval/papers.json`. The method and its limits are in `eval/golden_review.md`.

### Retrieval

Does the right paper come back? Measured on the 60 answerable questions of the golden set.

| Run | recall@1 | recall@5 | MRR |
| --- | --- | --- | --- |
| baseline (hybrid, equal weights) | 0.867 | 0.917 | 0.883 |
| vector-only | 0.917 | 0.983 | 0.950 |

Vector search alone is higher than the hybrid on recall@5 by 6.6 points (4 questions out of 60).
With 60 questions I can't yet say whether that difference is real; see the confidence intervals below.
Why the hybrid loses is in `DECISIONS.md`.

Reproduce: `uv run python -m rag_astro.eval_retrieval --name baseline`
and `uv run python -m rag_astro.eval_retrieval --name vector-only --mode vector`.

### Answers (judged by an LLM against a rubric)

| Run | Grounded | Answered and grounded | Wrong refusal | Correct refusal |
| --- | --- | --- | --- | --- |
| baseline | 0.817 (49/60) | 0.70 (42/60) | 0.133 (8/60) | 0.933 (14/15) |

- **Grounded:** share of answerable questions whose answer is fully supported by the retrieved sources.
  A refusal makes no claim, so it counts as grounded; 7 of the 49 are refusals.
- **Answered and grounded:** the same, counting only answers that were not refusals.
- **Wrong refusal:** share of answerable questions the system refused.
- **Correct refusal:** share of unanswerable questions the system refused.

Where the 8 wrong refusals come from: in 5 the right paper was not retrieved; in 3 it was,
but the retrieved chunk held the first half of the abstract and the result is in the second.
None was the generator refusing with the answer in front of it.

Reproduce: `uv run python -m rag_astro.run_eval --name baseline --note "hybrid, chunk 800, k=5"`.
Every run is appended to `results/runs.csv` with its settings.

These numbers were graded with rubric v1. After the calibration below, the baseline was
graded again with rubric v3, and that run (`baseline-v3`) is the reference for the experiments:

| Run | Grounded | Wrong refusal | Correct refusal |
| --- | --- | --- | --- |
| baseline-v3 | 0.867 (52/60) | 0.200 (12/60) | 1.000 (15/15) |

Under v3 a partial answer ("the sources give percentages, not counts", then the percentages)
counts as a refusal: 4 of the 12. Full refusals are the same 8.

### Can the judge be trusted?

The reference labels for 30 baseline answers came from a second LLM (Claude, in a chat
session) that checked each claim against the printed sources; I entered them. They are not
independent human labels, for two reasons: the judge is also a Claude model, so a shared
blind spot would not show up as disagreement; and the labelling was not fully blind, since
that session had already seen the judge's rejected claims for 4 of the 30 answers.

Rubric v1: raw agreement 0.833, Cohen's kappa -0.087.

| | Judge: not grounded | Judge: grounded |
| --- | --- | --- |
| **Reference: not grounded** | 0 | 2 |
| **Reference: grounded** | 3 | 25 |

Agreement is high only because almost every answer is grounded; on the answers either side
rejected, they never agreed. All five disagreements were about the same boundary: a one-step
inference, a comment about the source, a turn of phrase. None was an invented number or name.

Two revisions of the rubric, same 30 answers (one reference label was corrected after the
judge turned out to be right about it):

| Rubric | Agreement | Kappa | Judge rejected | Both rejected |
| --- | --- | --- | --- | --- |
| v1 | 0.833 | -0.087 | 3 | 0 |
| v2: defines inference, statements about sources, cut-off sentences | 0.733 | 0.104 | 8 | 1 |
| v3: grades only claims about the subject | 0.800 | 0.302 | 7 | 2 |

Kept v3 and stopped tuning: on the 30, kappa was still below 0.4.

Then 7 more answers were labelled: every answer the judge rejected in the baseline that was
not in the sample (not blind: I knew the judge had rejected them). The reference rejected 6.
On all 37, with v3: agreement 0.811, kappa 0.538.

| | Judge: not grounded | Judge: grounded |
| --- | --- | --- |
| **Reference: not grounded** | 7 | 2 |
| **Reference: grounded** | 5 | 23 |

When the judge says "grounded" the reference agrees in 23 of 25 cases (92%); when it says
"not grounded", in 7 of 12 (58%). Between two runs with the same rubric the judge changed
its verdict on 2 of the 37 answers.

What this means for the numbers below: the judge is somewhat strict and slightly noisy.
Groundedness is a lower bound and is used to compare runs graded by the same rubric. A
rejection is read before it is counted as a failure.

### Is the difference real?

Hybrid search with equal weights against vector search alone, both graded by rubric v3.

| Metric | baseline-v3 (hybrid) | vector-only | Difference (95% CI) | Verdict |
| --- | --- | --- | --- | --- |
| recall@5 | 0.917 | 0.983 | +0.067 [+0.017, +0.133] | real |
| MRR | 0.883 | 0.950 | +0.067 [+0.008, +0.143] | real |
| Grounded | 0.867 | 0.850 | -0.017 [-0.133, +0.100] | could be noise |
| Refused | 0.200 | 0.100 | -0.100 [-0.183, -0.033] | real |
| Useful (grounded and not a refusal) | 0.683 | 0.767 | +0.083 [-0.050, +0.217] | could be noise |

Intervals are paired bootstrap over the same 60 questions. "Real" means the interval excludes zero.

The retrieval difference is real by a small margin: 4 questions, all in the same direction.
Refusals fell from 12 to 6, and that is real too. Groundedness alone hides it, because a
refusal counts as grounded. Useful answers rose from 41 to 46, but that is not established:
some of the questions that stopped being refused got an answer the judge rejected.
One run of 60 questions has a 95% interval about 9 points wide each way
(vector-only grounded: [0.750, 0.933]), so differences of 2 or 3 points are not evidence.
