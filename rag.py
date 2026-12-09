import sys
import anthropic, psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()   # reads ANTHROPIC_API_KEY from .env
DSN = "postgresql://postgres:postgres@localhost:5432/postgres"
model = SentenceTransformer("BAAI/bge-small-en-v1.5")
llm = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

SYSTEM = ("Answer only from the numbered sources. Cite them like [1]. "
          "If the sources do not contain the answer, say you don't know.")

def vector_search(conn, question, k=20):
    q = model.encode(QUERY_PREFIX + question, normalize_embeddings=True)
    rows = conn.execute("SELECT id FROM chunks ORDER BY embedding <=> %s LIMIT %s", (q, k))
    return [r[0] for r in rows]

def keyword_search(conn, question, k=20):
    # plainto_tsquery stems the words and joins them with AND (&);
    # swapping in OR (|) lets a chunk match any of the words
    rows = conn.execute(
        """SELECT id FROM chunks,
                  to_tsquery('simple', replace(plainto_tsquery('english', %s)::text, '&', '|')) AS q
           WHERE tsv @@ q ORDER BY ts_rank_cd(tsv, q) DESC LIMIT %s""", (question, k))
    return [r[0] for r in rows]

def rrf(rankings, c=60):
    scores = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (c + rank)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)

def retrieve(conn, question, k=5):
    fused = rrf([vector_search(conn, question), keyword_search(conn, question)])[:k]
    ids = [chunk_id for chunk_id, _ in fused]
    rows = {r[0]: r[1:] for r in conn.execute(
        "SELECT id, paper_id, title, content FROM chunks WHERE id = ANY(%s)", (ids,))}
    return [(*rows[chunk_id], score) for chunk_id, score in fused]

def answer(question, k=5):
    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        hits = retrieve(conn, question, k)
    sources = "\n\n".join(f"[{i}] ({h[0]}) {h[1]}\n{h[2]}" for i, h in enumerate(hits, 1))
    msg = llm.messages.create(
        model="claude-haiku-5-5", max_tokens=1500, system=SYSTEM,
        messages=[{"role": "user", "content": f"Sources:\n{sources}\n\nQuestion: {question}"}])
    text = "".join(b.text for b in msg.content if b.type == "text")   # skip non-text blocks
    return text, hits

if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "What drives quenching of star formation in satellite galaxies?"
    text, hits = answer(question)
    print(text)
    for h in hits:
        print(f"{h[3]:.4f}  {h[0]}  {h[1][:70]}")
