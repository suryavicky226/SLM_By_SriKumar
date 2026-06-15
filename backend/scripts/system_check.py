from app.retrieval.hybrid_retriever import HybridRetriever

test_queries = [
    "IPC 302 punishment",
    "freedom of speech",
    "contract breach",
    "tenant eviction",
    "Article 21 right to life",
    "murder under IPC",
    "cheating IPC 420",
]

retriever = HybridRetriever()

print("\n================ SYSTEM CHECK ================\n")

for q in test_queries:
    print(f"\nQUERY: {q}\n")

    docs = retriever.retrieve(q, top_k=5)

    for d in docs:
        print(d["year"], d["title"], d["score"])

    print("-" * 60)