from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class DocumentChunk:
    content: str
    metadata: Optional[dict] = None


@dataclass
class ParsedDocument:
    text: str
    chunks: List[DocumentChunk]


class IDocumentService(ABC):

    @abstractmethod
    async def process_document(self, file_path: str) -> ParsedDocument:
        pass

    @abstractmethod
    async def chunk_document(self, text: str) -> List[DocumentChunk]:
        pass