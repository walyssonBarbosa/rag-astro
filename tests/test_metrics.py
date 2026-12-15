from rag_astro.eval_retrieval import recall_at_k, reciprocal_rank, unique

def test_recall_at_k():
    assert recall_at_k(["a", "b", "c"], ["c"], 5) == 1.0
    assert recall_at_k(["a", "b", "c"], ["c"], 2) == 0.0
    assert recall_at_k([], ["c"], 5) == 0.0

def test_reciprocal_rank():
    assert reciprocal_rank(["a", "b", "c"], ["a"]) == 1.0
    assert reciprocal_rank(["a", "b", "c"], ["c"]) == 1 / 3
    assert reciprocal_rank(["a", "b"], ["z"]) == 0.0
    assert reciprocal_rank(["a", "b", "c"], ["b", "c"]) == 0.5      # the first relevant one counts

def test_unique_keeps_first_position():
    assert unique(["a", "a", "b", "a"]) == ["a", "b"]
