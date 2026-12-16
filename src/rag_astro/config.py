"""Every setting an experiment may change lives here, so each run can record what it used."""
PAPERS = "eval/papers.json"   # the frozen corpus every result was measured on
DSN = "postgresql://postgres:postgres@localhost:5432/postgres"
EMBED_MODEL = "BAAI/bge-small-en-v1.5" # 384-dimensional vectors
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
RRF_WEIGHTS = (1.0, 1.0)      # (vector, keyword): how much each list counts in the fusion
ANSWER_MODEL = "claude-haiku-5-5"
JUDGE_MODEL = "claude-sonnet-5-5"
FULL_ABSTRACT = False         # True: the generator reads the whole abstract of each retrieved paper
