"""Document service implementation."""

import asyncio
from typing import List, Optional, Dict, Any
from pathlib import Path
import fitz  # PyMuPDF
from docx import Document
import re

from .interface import (
    IDocumentService,
    ParsedDocument,
    DocumentChunk
)

from uuid import UUID

from app.services.embeddings import IEmbeddingsService
from app.repositories.vector import IVectorRepository
from app.repositories.search import ISearchRepository
from app.repositories.database import IDatabaseRepository
from app.adapters.ocr import TesseractOCRAdapter


class DocumentService(IDocumentService):
    """Document service for parsing, chunking, and indexing documents."""
    
    def __init__(
        self,
        embeddings_service: IEmbeddingsService,
        vector_repository: IVectorRepository,
        search_repository: ISearchRepository,
        database_repository: IDatabaseRepository,
        ocr_adapter: Optional[TesseractOCRAdapter] = None
    ):
        self.embeddings_service = embeddings_service
        self.vector_repository = vector_repository
        self.search_repository = search_repository
        self.database_repository = database_repository
        self.ocr_adapter = ocr_adapter or TesseractOCRAdapter(
            settings.TESSERACT_PATH,
            settings.TESSERACT_LANG
        )
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
    
    async def parse(
        self,
        file_path: str,
        mime_type: str
    ) -> ParsedDocument:
        """Parse a document file."""
        file_path = Path(file_path)
        
        if mime_type == "application/pdf":
            return await self._parse_pdf(file_path)
        elif mime_type in [
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword"
        ]:
            return await self._parse_docx(file_path)
        elif mime_type.startswith("text/"):
            return await self._parse_text(file_path)
        elif mime_type.startswith("image/"):
            return await self._parse_image(file_path)
        else:
            raise ValueError(f"Unsupported mime type: {mime_type}")
    
    async def _parse_pdf(self, file_path: Path) -> ParsedDocument:
        """Parse PDF document."""
        doc = fitz.open(file_path)
        text_parts = []
        
        for page in doc:
            text = page.get_text()
            text_parts.append(text)
        
        content = "\n\n".join(text_parts)
        
        return ParsedDocument(
            content=content,
            metadata={
                "page_count": len(doc),
                "file_type": "pdf"
            },
            page_count=len(doc)
        )
    
    async def _parse_docx(self, file_path: Path) -> ParsedDocument:
        """Parse DOCX document."""
        doc = Document(file_path)
        text_parts = []
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        
        content = "\n\n".join(text_parts)
        
        return ParsedDocument(
            content=content,
            metadata={
                "paragraph_count": len(text_parts),
                "file_type": "docx"
            }
        )
    
    async def _parse_text(self, file_path: Path) -> ParsedDocument:
        """Parse plain text document."""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return ParsedDocument(
            content=content,
            metadata={
                "file_type": "text"
            }
        )
    
    async def _parse_image(self, file_path: Path) -> ParsedDocument:
        """Parse image using OCR."""
        text = await self.ocr_adapter.extract_text_from_image(str(file_path))
        
        return ParsedDocument(
            content=text,
            metadata={
                "file_type": "image",
                "ocr_used": True
            }
        )
    
    async def chunk(
        self,
        content: str,
        chunk_size: int = 512,
        overlap: int = 50,
        strategy: str = "semantic"
    ) -> List[DocumentChunk]:
        """Chunk document content."""
        if strategy == "semantic":
            return await self._semantic_chunking(content, chunk_size, overlap)
        elif strategy == "fixed":
            return await self._fixed_chunking(content, chunk_size, overlap)
        else:
            return await self._recursive_chunking(content, chunk_size, overlap)
    
    async def _semantic_chunking(
        self,
        content: str,
        chunk_size: int,
        overlap: int
    ) -> List[DocumentChunk]:
        """Semantic chunking based on paragraphs."""
        # Split by paragraphs
        paragraphs = re.split(r'\n\s*\n', content)
        
        chunks = []
        current_chunk = ""
        chunk_index = 0
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            if len(current_chunk) + len(paragraph) + 2 <= chunk_size:
                current_chunk += paragraph + "\n\n"
            else:
                if current_chunk:
                    chunks.append(DocumentChunk(
                        content=current_chunk.strip(),
                        chunk_index=chunk_index,
                        metadata={"strategy": "semantic"}
                    ))
                    chunk_index += 1
                
                # If paragraph is too long, split it
                if len(paragraph) > chunk_size:
                    sub_chunks = await self._fixed_chunking(paragraph, chunk_size, overlap)
                    for sub_chunk in sub_chunks:
                        chunks.append(DocumentChunk(
                            content=sub_chunk.content,
                            chunk_index=chunk_index,
                            metadata={"strategy": "semantic_fixed"}
                        ))
                        chunk_index += 1
                    current_chunk = ""
                else:
                    current_chunk = paragraph + "\n\n"
        
        if current_chunk.strip():
            chunks.append(DocumentChunk(
                content=current_chunk.strip(),
                chunk_index=chunk_index,
                metadata={"strategy": "semantic"}
            ))
        
        return chunks
    
    async def _fixed_chunking(
        self,
        content: str,
        chunk_size: int,
        overlap: int
    ) -> List[DocumentChunk]:
        """Fixed-size chunking with overlap."""
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(content):
            end = start + chunk_size
            chunk = content[start:end]
            
            # Try to break at word boundary
            if end < len(content) and not content[end].isspace():
                last_space = chunk.rfind(' ')
                if last_space > 0:
                    chunk = chunk[:last_space]
                    end = start + last_space
            
            chunks.append(DocumentChunk(
                content=chunk.strip(),
                chunk_index=chunk_index,
                metadata={"strategy": "fixed"}
            ))
            
            start = end - overlap
            chunk_index += 1
        
        return chunks
    
    async def _recursive_chunking(
        self,
        content: str,
        chunk_size: int,
        overlap: int
    ) -> List[DocumentChunk]:
        """Recursive character chunking."""
        return await self._fixed_chunking(content, chunk_size, overlap)
    
    async def index(
        self,
        document_id: UUID,
        chunks: List[DocumentChunk]
    ) -> bool:
        """Index document chunks."""
        # Save chunks to database
        chunk_ids = []
        for chunk in chunks:
            chunk_id = await self.database_repository.create_document_chunk(
                document_id=document_id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                metadata=chunk.metadata
            )
            chunk_ids.append(chunk_id)
        
        # Generate embeddings
        texts = [chunk.content for chunk in chunks]
        embeddings = await self.embeddings_service.embed(texts)
        
        # Insert into vector database
        await self.vector_repository.insert(
            vectors=embeddings,
            ids=chunk_ids,
            metadata=[
                {
                    "document_id": str(document_id),
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    **chunk.metadata
                }
                for chunk in chunks
            ]
        )
        
        # Insert into search index
        for chunk_id, chunk in zip(chunk_ids, chunks):
            await self.search_repository.index(
                document_id=document_id,
                chunk_id=chunk_id,
                content=chunk.content,
                metadata={
                    "document_id": str(document_id),
                    "chunk_index": chunk.chunk_index,
                    **chunk.metadata
                }
            )
        
        return True
    
    async def process_document(
        self,
        file_path: str,
        mime_type: str,
        document_id: UUID
    ) -> bool:
        """Complete document processing pipeline."""
        try:
            # Parse document
            parsed = await self.parse(file_path, mime_type)
            
            # Chunk content
            chunks = await self.chunk(
                parsed.content,
                self.chunk_size,
                self.chunk_overlap
            )
            
            # Index chunks
            await self.index(document_id, chunks)
            
            # Update document status
            await self.database_repository.update_document(
                document_id,
                status="indexed",
                page_count=parsed.page_count,
                indexed_at=parsed.metadata
            )
            
            return True
        except Exception as e:
            # Update document status to failed
            await self.database_repository.update_document(
                document_id,
                status="failed"
            )
            raise e
    
    async def extract_text_from_image(
        self,
        image_path: str
    ) -> str:
        """Extract text from image using OCR."""
        return await self.ocr_adapter.extract_text_from_image(image_path)
    
    async def health_check(self) -> bool:
        """Check document service health."""
        checks = await asyncio.gather(
            self.embeddings_service.health_check(),
            self.vector_repository.health_check(),
            self.search_repository.health_check(),
            self.database_repository.health_check(),
            return_exceptions=True
        )
        
        return all(isinstance(check, bool) and check for check in checks)
