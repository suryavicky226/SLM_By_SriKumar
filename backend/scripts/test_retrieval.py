
import sys
import os

sys.path.append(
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            ".."
        )
    )
)

from app.retrieval.hybrid_retriever import HybridRetriever

retriever = HybridRetriever()

queries = [
     "murder case",
    "land dispute",
    "property dispute",
    "motor accident compensation",
    "contract breach",
    "cheque bounce",
    "divorce case",
    "criminal appeal",
    "supreme court judgement on murder",
    "consumer dispute"
    "IPC Section 420",
    "IPC 302",
    "Article 21",
    "What is murder",
    "Land dispute case"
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