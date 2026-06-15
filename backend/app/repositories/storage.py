"""Storage repository interface for abstracting storage operations."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from pathlib import Path


class IStorageRepository(ABC):
    """Abstract base class for storage operations."""

    @abstractmethod
    async def upload(
        self,
        file_path: str,
        content: bytes,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Upload file content to storage.
        
        Returns the stored file path/URL.
        """
        pass

    @abstractmethod
    async def download(self, file_path: str) -> bytes:
        """Download file content from storage."""
        pass

    @abstractmethod
    async def delete(self, file_path: str) -> bool:
        """Delete file from storage."""
        pass

    @abstractmethod
    async def exists(self, file_path: str) -> bool:
        """Check if file exists in storage."""
        pass

    @abstractmethod
    async def get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get file metadata (size, created_at, etc.)."""
        pass

    @abstractmethod
    async def list_files(
        self,
        prefix: str = "",
        limit: int = 100
    ) -> List[str]:
        """List files in storage with optional prefix filter."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check storage health."""
        pass
