import argparse, csv, datetime, json, pathlib
import psycopg
from pgvector.psycopg import register_vector
from rag_astro import config
from rag_astro.eval_retrieval import search, score_retrieval
from rag_astro.golden import load_golden
from rag_astro.judge import judge, RUBRIC_VERSION
from rag_astro.rag import generate

def share(rows, key):
    return round(sum(bool(r[key]) for r in rows) / len(rows), 3) if rows else None

def summarize(rows):
    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]
    return {"recall@5": share(answerable, "recall@5"),
            "mrr": round(sum(r["rr"] for r in answerable) / len(answerable), 3),
            "grounded": share(answerable, "grounded"),
            "wrong_refusal": share(answerable, "refused"),
            "correct_refusal": share(unanswerable, "refused")}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--mode", default="hybrid", choices=["hybrid", "vector", "rerank"])
    parser.add_argument("--note", default="")
    parser.add_argument("--resume", action="store_true", help="continue a run that stopped halfway")
    args = parser.parse_args()

    pathlib.Path("results").mkdir(exist_ok=True)
    path = pathlib.Path(f"results/{args.name}.jsonl")
    rows = [json.loads(line) for line in open(path)] if args.resume and path.exists() else []
    if rows:
        print(f"resuming {args.name}: {len(rows)} answers already saved")
    with psycopg.connect(config.DSN) as conn, open(path, "a" if rows else "w") as out:
        register_vector(conn)
        for n, g in enumerate(load_golden(), 1):
            if n <= len(rows):
                continue
            hits = search(conn, g["q"], args.mode)
            answer, sources = generate(g["q"], hits)
            verdict = judge(sources, answer)
            rows.append({"q": g["q"], "answerable": g["answerable"], **score_retrieval(hits, g["relevant"]),
                         "answer": answer, "sources": sources, "grounded": verdict.grounded,
                         "refused": verdict.refused, "unsupported_claims": verdict.unsupported_claims})
            out.write(json.dumps(rows[-1]) + "\n")
            out.flush()             # on disk now: a crash after this line loses nothing
            print(n, "grounded" if verdict.grounded else "NOT grounded", "| refused" if verdict.refused else "")

    summary = {"run": args.name, "date": datetime.date.today().isoformat(), "mode": args.mode,
               "embed_model": config.EMBED_MODEL, "chunk_size": config.CHUNK_SIZE,
               "answer_model": config.ANSWER_MODEL, "judge_model": config.JUDGE_MODEL,
               "rubric": RUBRIC_VERSION, "questions": len(rows), **summarize(rows), "note": args.note}
    runs = pathlib.Path("results/runs.csv")
    is_new = not runs.exists()
    with runs.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary))
        if is_new:
            writer.writeheader()
        writer.writerow(summary)
    print(summary)
