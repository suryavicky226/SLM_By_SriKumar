import os
import pickle
from typing import List, Dict

import faiss
from sentence_transformers import SentenceTransformer


class LocalLegalFAISSEngine:

    def __init__(self):

        print("🧠 Initializing Legal Retrieval Engine...")

        self.model = SentenceTransformer(
            "BAAI/bge-base-en-v1.5"
        )

        self.index = None
        self.metadata = None

        print("✅ BGE model loaded.")

    def load_local_faiss(
        self,
        index_path: str,
        metadata_path: str
    ):

        try:

            # -----------------------------
            # Metadata
            # -----------------------------
            if not os.path.exists(metadata_path):
                raise FileNotFoundError(
                    f"Metadata file not found:\n{metadata_path}"
                )

            print(
                f"📚 Loading metadata:\n{metadata_path}"
            )

            with open(
                metadata_path,
                "rb"
            ) as f:

                self.metadata = pickle.load(f)

            print(
                f"✅ Metadata loaded: "
                f"{len(self.metadata)} records"
            )

            # -----------------------------
            # FAISS
            # -----------------------------
            if not os.path.exists(index_path):
                raise FileNotFoundError(
                    f"FAISS index not found:\n{index_path}"
                )

            print(
                f"⚡ Loading FAISS:\n{index_path}"
            )

            self.index = faiss.read_index(
                index_path
            )

            print(
                f"✅ FAISS vectors: "
                f"{self.index.ntotal}"
            )

            print(
                f"✅ FAISS dimension: "
                f"{self.index.d}"
            )

            # -----------------------------
            # Validation
            # -----------------------------
            if len(self.metadata) != self.index.ntotal:

                print(
                    "⚠️ Metadata count and vector count mismatch!"
                )

                print(
                    f"Metadata: {len(self.metadata)}"
                )

                print(
                    f"Vectors: {self.index.ntotal}"
                )

            else:

                print(
                    "✅ Metadata ↔ FAISS verified."
                )

        except Exception as e:

            print(
                f"❌ FAISS Load Error:\n{e}"
            )

            raise

    def query_context(
        self,
        user_query: str,
        top_k: int = 10
    ) -> List[Dict]:

        try:

            if self.index is None:

                print("⚠️ FAISS not loaded.")
                return []

            if self.metadata is None:

                print("⚠️ Metadata not loaded.")
                return []

            query_embedding = self.model.encode(
                [user_query],
                normalize_embeddings=True,
                convert_to_numpy=True
            )

            query_embedding = query_embedding.astype(
                "float32"
            )

            distances, indices = self.index.search(
                query_embedding,
                top_k
            )

            results = []

            for rank, idx in enumerate(indices[0]):

                if idx < 0:
                    continue

                try:

                    row = self.metadata[idx]

                    results.append(
                        {
                            "text": row.get(
                                "summary",
                                ""
                            ),
                            "metadata": {
                                "title": row.get(
                                    "title",
                                    ""
                                ),
                                "year": row.get(
                                    "year",
                                    ""
                                ),
                                "case_id": row.get(
                                    "case_id",
                                    ""
                                ),
                                "score": round(
                                    float(
                                        distances[0][rank]
                                    ),
                                    4
                                )
                            }
                        }
                    )

                except Exception as row_error:

                    print(
                        f"⚠️ Row Error: {row_error}"
                    )

            print(
                f"🔍 Retrieved "
                f"{len(results)} documents."
            )

            return results

        except Exception as e:

            print(
                f"❌ Retrieval Error:\n{e}"
            )

            return []

    def debug_search(
        self,
        query: str,
        top_k: int = 5
    ):

        results = self.query_context(
            query,
            top_k
        )

        print("\n" + "=" * 80)
        print("QUERY:", query)
        print("=" * 80)

        for i, doc in enumerate(results):

            print(
                f"\n[{i+1}] "
                f"{doc['metadata']['title']}"
            )

            print(
                f"Year: "
                f"{doc['metadata']['year']}"
            )

            print(
                f"Score: "
                f"{doc['metadata']['score']}"
            )

            print(
                f"Case ID: "
                f"{doc['metadata']['case_id']}"
            )

            print(
                doc["text"][:500]
            )

            print("-" * 80)


rag_engine = LocalLegalFAISSEngine()