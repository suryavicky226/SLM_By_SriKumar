"""Reranker service interface for abstracting reranking operations."""

from abc import ABC, abstractmethod
from typing import List, Optional


class RerankResult:
    """Result from reranking operation."""
    def __init__(
        self,
        index: int,
        score: float,
        document: str
    ):
        self.index = index
        self.score = score
        self.document = document


class IRerankerService(ABC):
    """Abstract base class for reranking operations."""

    @abstractmethod
    async def rerank(
        self,
        query: str,
        documents: List[str],
        top_k: Optional[int] = None
    ) -> List[RerankResult]:
        """Rerank documents based on query relevance.
        
        Args:
            query: The search query
            documents: List of document strings to rerank
            top_k: Number of top results to return (None for all)
            
        Returns:
            List of RerankResult sorted by relevance score
        """
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """Get the current model name."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check reranker service health."""
        pass
