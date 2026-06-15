"""Search repository interface for abstracting search operations."""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from uuid import UUID


class SearchResult:
    """Result from search operation."""
    def __init__(
        self,
        chunk_id: UUID,
        document_id: UUID,
        content: str,
        score: float,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.chunk_id = chunk_id
        self.document_id = document_id
        self.content = content
        self.score = score
        self.metadata = metadata or {}


class ISearchRepository(ABC):
    """Abstract base class for search operations."""

    @abstractmethod
    async def index(
        self,
        document_id: UUID,
        chunk_id: UUID,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Index a document chunk for search."""
        pass

    @abstractmethod
    async def search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search indexed content."""
        pass

    @abstractmethod
    async def delete(self, document_id: UUID) -> bool:
        """Delete all indexed content for a document."""
        pass

    @abstractmethod
    async def delete_chunk(self, chunk_id: UUID) -> bool:
        """Delete a specific chunk from index."""
        pass

    @abstractmethod
    async def autocomplete(
        self,
        prefix: str,
        limit: int = 10
    ) -> List[str]:
        """Get autocomplete suggestions."""
        pass

    @abstractmethod
    async def get_count(self) -> int:
        """Get total number of indexed chunks."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check search engine health."""
        pass
