import re
from rank_bm25 import BM25Okapi


class BM25Retriever:

    def __init__(self):
        self.documents = []
        self.bm25 = None
        self.tokenized_corpus = []

    def build(self, documents):
        """
        documents:
        [
            {
                "title": "...",
                "summary": "...",
                "year": "...",
                "case_id": "..."
            }
        ]
        """

        self.documents = documents

        def tokenize(text):
            text = text or ""
            return re.findall(r"\w+", text.lower())

        self.tokenized_corpus = [
            tokenize(
                doc.get("summary", "") + " " + doc.get("title", "")
            )
            for doc in documents
        ]

        self.bm25 = BM25Okapi(self.tokenized_corpus)

        print(f"BM25 index built with {len(documents)} documents")

        if documents:
            print("Metadata fields:", documents[0].keys())

    def search(self, query, top_k=5):

        if self.bm25 is None:
            return []

        query_tokens = re.findall(r"\w+", query.lower())

        scores = self.bm25.get_scores(query_tokens)

        ranked = sorted(
            enumerate(scores),
            key=lambda x: x[1],
            reverse=True
        )[:top_k]

        results = []

        for idx, score in ranked:
            doc = self.documents[idx]

            results.append({
                "score": float(score),
                "text": doc.get("summary", ""),
                "title": doc.get("title", "Unknown Case"),
                "year": doc.get("year", "Unknown"),
                "case_id": doc.get("case_id", "")
            })

        return results