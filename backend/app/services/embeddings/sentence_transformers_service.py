"""Sentence Transformers embedding service."""

from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer

from app.services.embeddings.interface import IEmbeddingsService


class SentenceTransformersEmbeddingsService(IEmbeddingsService):
    """Embedding service using Sentence Transformers."""

    def __init__(self):
        self.model = SentenceTransformer("BAAI/bge-base-en-v1.5")

    async def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.
        """
        embedding = self.model.encode(text)
        return np.array(embedding)

    async def embed_texts(self, texts: List[str]) -> List[np.ndarray]:
        """
        Generate embeddings for multiple texts.
        """
        embeddings = self.model.encode(texts)

        return [np.array(embedding) for embedding in embeddings]

    async def health_check(self) -> bool:
        """
        Check if embedding model is working.
        """
        try:
            self.model.encode("test")
            return True
        except Exception:
            return False