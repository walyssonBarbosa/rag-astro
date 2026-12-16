import json, sys

def load(name):
    return [json.loads(line) for line in open(f"results/{name}.jsonl")]

def useful(row):
    """An answer the reader can use: grounded, and not a refusal."""
    return bool(row["grounded"] and not row["refused"])

if __name__ == "__main__":
    name_a, name_b = sys.argv[1], sys.argv[2]
    gained = lost = 0
    for n, (a, b) in enumerate(zip(load(name_a), load(name_b)), 1):
        if not a["answerable"] or useful(a) == useful(b):
            continue
        gained, lost = gained + useful(b), lost + useful(a)
        print(f"{n:3d} {'gained' if useful(b) else 'LOST':6s}  recall@5 {a['recall@5']:.0f}->{b['recall@5']:.0f}  "
              f"refused {str(a['refused']):5s}->{str(b['refused']):5s}  {a['q'][:60]}")
    print(f"\n{name_b} against {name_a}: {gained} gained, {lost} lost")
