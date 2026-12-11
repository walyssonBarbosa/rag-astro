import json, psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from rag_astro.config import DSN, EMBED_MODEL, CHUNK_SIZE, CHUNK_OVERLAP

model = SentenceTransformer(EMBED_MODEL)

def chunk(text, size=800, overlap=150):
    step = size - overlap
    return [text[i:i + size] for i in range(0, max(len(text) - overlap, 1), step)]

papers = json.load(open("data/papers.json"))
with psycopg.connect(DSN, autocommit=True) as conn:
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    conn.execute("DROP TABLE IF EXISTS chunks")
    conn.execute("""CREATE TABLE chunks (
        id serial PRIMARY KEY, paper_id text, title text, content text,
        embedding vector(384),
        tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED)""")
    conn.execute("CREATE INDEX ON chunks USING gin (tsv)")
    for p in papers:
        pieces = [f"{p['title']}. {piece}" for piece in chunk(p["abstract"], CHUNK_SIZE, CHUNK_OVERLAP)]
        vectors = model.encode(pieces, normalize_embeddings=True)  # passages: no prefix
        for text, vec in zip(pieces, vectors):
            conn.execute(
                "INSERT INTO chunks (paper_id, title, content, embedding) VALUES (%s, %s, %s, %s)",
                (p["id"], p["title"], text, vec))
    print(conn.execute("SELECT count(*) FROM chunks").fetchone()[0], "chunks indexed")
