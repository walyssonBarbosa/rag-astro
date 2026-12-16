import numpy as np

def bootstrap_ci(values, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    v = np.asarray(values, dtype=float)
    means = [rng.choice(v, len(v)).mean() for _ in range(n)]
    return np.percentile(means, [2.5, 97.5])

def paired_diff_ci(run_a, run_b, n=2000, seed=0):
    """Per-question metric for two runs, same question order. Returns the CI of (b - a)."""
    diff = np.asarray(run_b, dtype=float) - np.asarray(run_a, dtype=float)
    return bootstrap_ci(diff, n, seed)
