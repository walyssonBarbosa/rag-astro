import sys, psycopg
from pgvector.psycopg import register_vector
from rag_astro.rag import DSN, vector_search, keyword_search, retrieve

question = sys.argv[1]
with psycopg.connect(DSN) as conn:
    register_vector(conn)
    papers = dict(conn.execute("SELECT id, paper_id || '  ' || left(title, 60) FROM chunks").fetchall())
    for name, ids in [("vector only", vector_search(conn, question, 5)),
                      ("keyword only", keyword_search(conn, question, 5))]:
        print(f"\n{name}")
        for chunk_id in ids:
            print("  ", papers[chunk_id])
    print("\nhybrid")
    for paper_id, title, _, score in retrieve(conn, question, 5):
        print(f"   {paper_id}  {title[:60]}  {score:.4f}")
