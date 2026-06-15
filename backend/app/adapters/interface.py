"""Vector repository interface."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from uuid import UUID
import numpy as np


class IVectorRepository(ABC):
    """Interface for vector database operations."""

    @abstractmethod
    async def initialize(self, dimension: int) -> None:
        pass

    @abstractmethod
    async def insert(
        self,
        vectors: List[np.ndarray],
        ids: List[UUID],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        pass

    @abstractmethod
    async def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def delete(self, ids: List[UUID]) -> bool:
        pass

    @abstractmethod
    async def delete_by_document(self, document_id: UUID) -> bool:
        pass

    @abstractmethod
    async def get_count(self) -> int:
        pass

    @abstractmethod
    async def save_index(self, path: str) -> bool:
        pass

    @abstractmethod
    async def load_index(self, path: str) -> bool:
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        pass