"""Embeddings service interface for abstracting embeddings operations."""

from abc import ABC, abstractmethod
from typing import List
import numpy as np


class IEmbeddingsService(ABC):
    """Abstract base class for embeddings operations."""

    @abstractmethod
    async def embed(self, texts: List[str]) -> List[np.ndarray]:
        """Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings
            
        Returns:
            List of embedding arrays
        """
        pass

    @abstractmethod
    async def embed_single(self, text: str) -> np.ndarray:
        """Generate embedding for a single text.
        
        Args:
            text: Text string
            
        Returns:
            Embedding array
        """
        pass

    @abstractmethod
    def get_dimension(self) -> int:
        """Get the dimension of embeddings."""
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """Get the current model name."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check embeddings service health."""
        pass
