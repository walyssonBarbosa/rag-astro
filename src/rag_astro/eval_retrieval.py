import argparse, json, pathlib
import psycopg
from pgvector.psycopg import register_vector
from rag_astro.config import DSN
from rag_astro.golden import load_golden
from rag_astro.rag import retrieve

def recall_at_k(hit_ids, relevant, k):
    return float(any(h in relevant for h in hit_ids[:k]))

def reciprocal_rank(hit_ids, relevant):
    for rank, h in enumerate(hit_ids, 1):
        if h in relevant:
            return 1 / rank
    return 0.0

def unique(ids):
    """Two chunks of the same paper count as one result."""
    return list(dict.fromkeys(ids))

def search(conn, question, mode="hybrid", k=5):
    """mode: 'hybrid', 'vector' or 'rerank'. Returns rows of (paper_id, title, content, score)."""
    if mode == "rerank":
        from rag_astro.rerank import rerank
        return rerank(question, retrieve(conn, question, 20), k)
    return retrieve(conn, question, k, mode)

def score_retrieval(hits, relevant):
    ids = unique(h[0] for h in hits)
    return {"hit_ids": ids, "recall@1": recall_at_k(ids, relevant, 1),
            "recall@5": recall_at_k(ids, relevant, 5), "rr": reciprocal_rank(ids, relevant)}

def mean(rows, key):
    return sum(r[key] for r in rows) / len(rows)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--mode", default="hybrid", choices=["hybrid", "vector", "rerank"])
    args = parser.parse_args()

    rows = []
    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        for g in load_golden():
            if g["answerable"]:
                rows.append({"q": g["q"], **score_retrieval(search(conn, g["q"], args.mode), g["relevant"])})

    pathlib.Path("results").mkdir(exist_ok=True)
    with open(f"results/retrieval_{args.name}.jsonl", "w") as out:
        out.writelines(json.dumps(r) + "\n" for r in rows)
    print(f"{args.name}: {len(rows)} questions  recall@1={mean(rows, 'recall@1'):.3f}  "
          f"recall@5={mean(rows, 'recall@5'):.3f}  MRR={mean(rows, 'rr'):.3f}")
