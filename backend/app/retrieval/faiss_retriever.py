import pickle
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


class FAISSRetriever:

    def __init__(self, index_path, metadata_path):

        self.index = faiss.read_index(index_path)

        with open(metadata_path, "rb") as f:
            self.metadata = pickle.load(f)

        self.model = SentenceTransformer("BAAI/bge-base-en-v1.5")

        print(f"Loaded {self.index.ntotal} vectors")

    def search(self, query, top_k=5):

        query_embedding = self.model.encode(
            [query],
            normalize_embeddings=True
        )

        query_embedding = np.array(
            query_embedding,
            dtype=np.float32
        )

        scores, indices = self.index.search(
            query_embedding,
            top_k
        )

        results = []

        for score, idx in zip(scores[0], indices[0]):

            if idx == -1:
                continue

            item = self.metadata[idx]

            results.append({
                "score": float(score),
                "case_id": item.get("case_id", ""),
                "title": item.get("title", "Unknown"),
                "year": item.get("year", 0),
                "text": item.get("summary", ""),
                "full_text": item.get("clean_text", ""),
            })

        return results