"""Vector repository interface for abstracting vector database operations."""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from uuid import UUID
import numpy as np


class VectorSearchResult:
    """Result from vector search."""
    def __init__(
        self,
        chunk_id: UUID,
        document_id: UUID,
        score: float,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.chunk_id = chunk_id
        self.document_id = document_id
        self.score = score
        self.metadata = metadata or {}


class IVectorRepository(ABC):
    """Abstract base class for vector database operations."""

    @abstractmethod
    async def initialize(self, dimension: int) -> None:
        """Initialize the vector index with given dimension."""
        pass

    @abstractmethod
    async def insert(
        self,
        vectors: List[np.ndarray],
        ids: List[UUID],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """Insert vectors into the index."""
        pass

    @abstractmethod
    async def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorSearchResult]:
        """Search for similar vectors."""
        pass

    @abstractmethod
    async def delete(self, ids: List[UUID]) -> bool:
        """Delete vectors by IDs."""
        pass

    @abstractmethod
    async def delete_by_document(self, document_id: UUID) -> bool:
        """Delete all vectors for a document."""
        pass

    @abstractmethod
    async def get_count(self) -> int:
        """Get total number of vectors in index."""
        pass

    @abstractmethod
    async def save_index(self, path: str) -> bool:
        """Save index to disk."""
        pass

    @abstractmethod
    async def load_index(self, path: str) -> bool:
        """Load index from disk."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check vector database health."""
        pass
