import json
from rag_astro.config import PAPERS

GOLDEN = "eval/golden.jsonl"

def load_golden(path=GOLDEN):
    return [json.loads(line) for line in open(path) if line.strip()]

if __name__ == "__main__":
    rows = load_golden()
    known = {p["id"] for p in json.load(open(PAPERS))}
    answerable = [r for r in rows if r["answerable"]]
    problems = []
    for n, r in enumerate(rows, 1):
        if r["answerable"] and not r["relevant"]:
            problems.append(f"line {n}: answerable but no relevant paper")
        if not r["answerable"] and r["relevant"]:
            problems.append(f"line {n}: unanswerable but lists a paper")
        problems += [f"line {n}: unknown paper id {i}" for i in r["relevant"] if i not in known]
    if len({r["q"] for r in rows}) != len(rows):
        problems.append("duplicate questions")
    print(f"{len(answerable)} answerable, {len(rows) - len(answerable)} unanswerable")
    print("\n".join(problems) if problems else "golden set OK")
