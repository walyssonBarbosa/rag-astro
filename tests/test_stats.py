from rag_astro.stats import bootstrap_ci, paired_diff_ci

def test_interval_contains_the_mean():
    low, high = bootstrap_ci([1, 0, 1, 1, 0, 1, 0, 1, 1, 1])
    assert low < 0.7 < high

def test_identical_runs_have_zero_difference():
    low, high = paired_diff_ci([1, 0, 1, 1], [1, 0, 1, 1])
    assert low == 0 and high == 0

def test_clear_improvement_excludes_zero():
    low, high = paired_diff_ci([0] * 30 + [1] * 10, [1] * 40)
    assert low > 0
