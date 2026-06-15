from app.retrieval.faiss_retriever import FAISSRetriever

retriever = FAISSRetriever(
    "data/curated/legal_cases_faiss.index",
    "data/curated/legal_cases_metadata.pkl"
)

while True:

    q = input("Query: ")

    results = retriever.search(
        q,
        top_k=5
    )

    for r in results:

        print("\n")
        print(r["score"])
        print(r["title"])
        print(r["year"])
        print(r["text"][:500])