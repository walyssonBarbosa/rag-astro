import json, random, sys
from sklearn.metrics import cohen_kappa_score, confusion_matrix

LABELS = "eval/reference_labels.jsonl"

def label(run_name, n=30):
    """Shows n answers WITHOUT the judge's verdict and records yours."""
    rows = [json.loads(line) for line in open(f"results/{run_name}.jsonl")]
    sample = random.Random(1).sample(rows, min(n, len(rows)))
    with open(LABELS, "w") as out:
        for i, r in enumerate(sample, 1):
            print(f"\n{'=' * 80}\n[{i}/{len(sample)}] QUESTION: {r['q']}\n\nSOURCES:\n{r['sources']}\n\nANSWER:\n{r['answer']}\n")
            mine = ""
            while mine not in ("y", "n"):
                mine = input("Is every factual claim supported by the sources? (y/n) ").strip().lower()
            out.write(json.dumps({"q": r["q"], "sources": r["sources"], "answer": r["answer"],
                                  "human_grounded": mine == "y"}) + "\n")

def label_flagged(run_name):
    """Adds to the labels the answers the judge rejected in a run, so there are enough negatives to measure."""
    done = {json.loads(line)["q"] for line in open(LABELS)}
    rows = [json.loads(line) for line in open(f"results/{run_name}.jsonl")]
    todo = [r for r in rows if not r["grounded"] and r["q"] not in done]
    with open(LABELS, "a") as out:
        for i, r in enumerate(todo, 1):
            print(f"\n{'=' * 80}\n[{i}/{len(todo)}] QUESTION: {r['q']}\n\nSOURCES:\n{r['sources']}\n\nANSWER:\n{r['answer']}\n")
            mine = ""
            while mine not in ("y", "n"):
                mine = input("Is every factual claim supported by the sources? (y/n) ").strip().lower()
            out.write(json.dumps({"q": r["q"], "sources": r["sources"], "answer": r["answer"],
                                  "human_grounded": mine == "y"}) + "\n")

def compare():
    """Judges the labelled answers with the CURRENT rubric and compares with the reference labels."""
    from rag_astro.judge import judge, RUBRIC_VERSION
    rows = [json.loads(line) for line in open(LABELS)]
    human = [r["human_grounded"] for r in rows]
    model = [judge(r["sources"], r["answer"]).grounded for r in rows]
    agreement = sum(h == m for h, m in zip(human, model)) / len(rows)
    print(f"rubric {RUBRIC_VERSION}   answers: {len(rows)}   raw agreement: {agreement:.3f}   "
          f"kappa: {cohen_kappa_score(human, model):.3f}")
    print("rows = reference (not grounded, grounded), columns = judge (not grounded, grounded)")
    print(confusion_matrix(human, model, labels=[False, True]))
    print("\nDisagreements to read:")
    for r, h, m in zip(rows, human, model):
        if h != m:
            print(f"- reference: {h}  judge: {m}  {r['q']}")

if __name__ == "__main__":
    if sys.argv[1] == "label":
        label(sys.argv[2])
    elif sys.argv[1] == "label-flagged":
        label_flagged(sys.argv[2])
    else:
        compare()
