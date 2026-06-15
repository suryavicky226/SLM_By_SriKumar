import pickle
import re

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


class BNSRetriever:

    def __init__(self):

        self.index = faiss.read_index(
            "./data/curated/bns_faiss.index"
        )

        with open(
            "./data/curated/bns_metadata.pkl",
            "rb"
        ) as f:
            self.metadata = pickle.load(f)

        self.model = SentenceTransformer(
            "BAAI/bge-base-en-v1.5"
        )

        print(
            f"Loaded {self.index.ntotal} BNS sections"
        )

    def search(self, query, top_k=5):

        # --------------------------------------------------
        # DIRECT SECTION LOOKUP
        # Example:
        # "BNS Section 103"
        # "What is section 302"
        # --------------------------------------------------

        match = re.search(
            r"(?:bns\s*)?section\s+(\d+)",
            query.lower()
        )

        if match:

            section_no = match.group(1)

            exact_results = []

            for item in self.metadata:

                title = str(
                    item.get("title", "")
                ).lower()

                if f"section {section_no}" in title:

                    exact_results.append({
                        "score": 1.0,
                        "title": item.get("title"),
                        "summary": item.get("summary", ""),
                        "year": item.get("year"),
                        "case_id": item.get("case_id")
                    })

            if exact_results:
                return exact_results[:top_k]

        # --------------------------------------------------
        # VECTOR SEARCH FALLBACK
        # --------------------------------------------------

        query_embedding = self.model.encode(
            [query],
            normalize_embeddings=True
        )

        scores, indices = self.index.search(
            np.array(query_embedding, dtype=np.float32),
            top_k
        )

        results = []

        for score, idx in zip(
            scores[0],
            indices[0]
        ):

            if idx == -1:
                continue

            item = self.metadata[idx]

            results.append({
                "score": float(score),
                "title": item.get("title"),
                "summary": item.get("summary", ""),
                "year": item.get("year"),
                "case_id": item.get("case_id")
            })

        return results