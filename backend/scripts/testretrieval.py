from app.retrieval.hybrid_retriever import HybridRetriever

retriever = HybridRetriever()

queries = [
    "What is murder?",
    "Punishment for theft",
    "What is criminal intimidation?",
    "Cheating offence",
]

for q in queries:

    print("\n" + "=" * 80)
    print("QUERY:", q)
    print("=" * 80)

    results = retriever.retrieve(q, top_k=5)

    for i, doc in enumerate(results):

        print(f"\nRank {i+1}")

        print("Title:",
              doc.get("title"))

        print("Score:",
              doc.get("score"))

        print("Year:",
              doc.get("year"))

        print(
            doc.get("text", "")[:300]
        )

        print("-" * 80)