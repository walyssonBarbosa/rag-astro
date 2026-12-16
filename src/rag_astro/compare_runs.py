import json, sys
import numpy as np
from rag_astro.stats import bootstrap_ci, paired_diff_ci

METRICS = ["recall@5", "rr", "grounded", "refused", "useful"]

def load(name):
    return [json.loads(line) for line in open(f"results/{name}.jsonl")]

def value(row, metric):
    """One number per question. 'useful' is an answer that is grounded and is not a refusal."""
    if metric == "useful":
        return float(row["grounded"] and not row["refused"])
    return float(row[metric])

if __name__ == "__main__":
    name_a, name_b = sys.argv[1], sys.argv[2]
    a = [r for r in load(name_a) if r["answerable"]]
    b = [r for r in load(name_b) if r["answerable"]]
    assert [r["q"] for r in a] == [r["q"] for r in b], "the two runs must use the same golden set"
    print(f"{'metric':10s} {name_a:>12s} {name_b:>12s}   difference (95% CI)")
    for m in METRICS:
        va, vb = [value(r, m) for r in a], [value(r, m) for r in b]
        low, high = paired_diff_ci(va, vb)
        verdict = "real" if low > 0 or high < 0 else "could be noise"
        print(f"{m:10s} {np.mean(va):12.3f} {np.mean(vb):12.3f}   {np.mean(vb) - np.mean(va):+.3f} [{low:+.3f}, {high:+.3f}]  {verdict}")
    low, high = bootstrap_ci([float(r["grounded"]) for r in b])
    print(f"\n{name_b} grounded on its own: 95% CI [{low:.3f}, {high:.3f}]")
