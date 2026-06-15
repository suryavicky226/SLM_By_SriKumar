from app.retrieval.faiss_retriever import FAISSRetriever
from app.retrieval.bm25_retriever import BM25Retriever
from app.retrieval.bns_retriever import BNSRetriever


class HybridRetriever:
    if self._is_bns_query(query):

        print("\nBNS ROUTER ACTIVATED")
        print("QUERY:", query)

        results = self.bns.search(query)

        print("RESULT COUNT:", len(results))

        return results

    def __init__(self):

        self.faiss = FAISSRetriever(
            index_path="./data/curated/legal_cases_faiss.index",
            metadata_path="./data/curated/legal_cases_metadata.pkl"
        )

        self.bns = BNSRetriever()

        self.bm25 = BM25Retriever()

        self.bm25.build(self.faiss.metadata)

    def _is_bns_query(self, query):

        q = query.lower()

        keywords = [
            "bns",
            "section",
            "punishment",
            "offence",
            "offense",
            "imprisonment",
            "fine",
            "murder",
            "theft",
            "criminal intimidation",
            "cheating"
        ]

        return any(k in q for k in keywords)

    def retrieve(self, query, top_k=5):

        # Route BNS queries directly
        if self._is_bns_query(query):
            return self.bns.search(query)

        # Hybrid retrieval
        faiss_results = self.faiss.search(query, top_k)
        bm25_results = self.bm25.search(query, top_k)

        combined = faiss_results + bm25_results

        seen = set()
        unique_results = []

        for doc in combined:

            key = (
                doc.get("title", "")
                + doc.get("text", "")[:50]
            )

            if key not in seen:
                seen.add(key)
                unique_results.append(doc)

        unique_results.sort(
            key=lambda x: x.get("score", 0),
            reverse=True
        )

        return unique_results[:top_k]