import json, sys
from rag_astro.config import PAPERS
from dotenv import load_dotenv
from llama_index.core import Document, Settings, StorageContext, VectorStoreIndex
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.anthropic import Anthropic
from llama_index.vector_stores.postgres import PGVectorStore

load_dotenv()
Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")
Settings.llm = Anthropic(model="claude-haiku-5-5", max_tokens=1500)

def vector_store():
    return PGVectorStore.from_params(
        host="localhost", port=5432, database="postgres", user="postgres", password="postgres",
        table_name="chunks_llamaindex", embed_dim=384,
        hybrid_search=True, text_search_config="english")

def build():
    papers = json.load(open(PAPERS))
    docs = [Document(text=f"{p['title']}. {p['abstract']}",
                     metadata={"paper_id": p["id"], "title": p["title"]}) for p in papers]
    VectorStoreIndex.from_documents(
        docs, storage_context=StorageContext.from_defaults(vector_store=vector_store()), show_progress=True)

def ask(question):
    index = VectorStoreIndex.from_vector_store(vector_store())
    engine = index.as_query_engine(vector_store_query_mode="hybrid", similarity_top_k=5, sparse_top_k=5)
    response = engine.query(question)
    print(response)
    for node in response.source_nodes:
        print(f"{node.score or 0:.4f}  {node.node.metadata['paper_id']}  {node.node.metadata['title'][:70]}")

if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    else:
        ask(sys.argv[1])
