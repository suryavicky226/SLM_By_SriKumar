"""Document service interface for abstracting document operations."""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from uuid import UUID


class ParsedDocument:
    """Result from document parsing."""
    def __init__(
        self,
        content: str,
        metadata: Dict[str, Any],
        page_count: Optional[int] = None
    ):
        self.content = content
        self.metadata = metadata
        self.page_count = page_count


class DocumentChunk:
    """A chunk of a document."""
    def __init__(
        self,
        content: str,
        chunk_index: int,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.content = content
        self.chunk_index = chunk_index
        self.metadata = metadata or {}


class IDocumentService(ABC):
    """Abstract base class for document operations."""

    @abstractmethod
    async def parse(
        self,
        file_path: str,
        mime_type: str
    ) -> ParsedDocument:
        """Parse a document file.
        
        Args:
            file_path: Path to the file
            mime_type: MIME type of the file
            
        Returns:
            ParsedDocument with content and metadata
        """
        pass

    @abstractmethod
    async def chunk(
        self,
        content: str,
        chunk_size: int = 512,
        overlap: int = 50,
        strategy: str = "semantic"
    ) -> List[DocumentChunk]:
        """Chunk document content.
        
        Args:
            content: The document content
            chunk_size: Maximum size of each chunk
            overlap: Overlap between chunks
            strategy: Chunking strategy ('semantic', 'fixed', 'recursive')
            
        Returns:
            List of DocumentChunk objects
        """
        pass

    @abstractmethod
    async def index(
        self,
        document_id: UUID,
        chunks: List[DocumentChunk]
    ) -> bool:
        """Index document chunks.
        
        Args:
            document_id: ID of the document
            chunks: List of chunks to index
            
        Returns:
            True if successful
        """
        pass

    @abstractmethod
    async def process_document(
        self,
        file_path: str,
        mime_type: str,
        document_id: UUID
    ) -> bool:
        """Complete document processing pipeline.
        
        Args:
            file_path: Path to the file
            mime_type: MIME type of the file
            document_id: ID of the document
            
        Returns:
            True if successful
        """
        pass

    @abstractmethod
    async def extract_text_from_image(
        self,
        image_path: str
    ) -> str:
        """Extract text from image using OCR.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Extracted text
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check document service health."""
        pass
