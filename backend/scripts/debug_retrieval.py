from app.retrieval.hybrid_retriever import HybridRetriever

retriever = HybridRetriever()

faiss = retriever.faiss  # access FAISSRetriever instance

print("Total vectors:", faiss.index.ntotal)

print("\nTop results for same query across years:\n")

results = faiss.search("IPC 302 punishment", top_k=10)

for doc in results:
    print(doc["year"], doc["title"], doc["score"])