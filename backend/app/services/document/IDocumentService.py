from abc import ABC, abstractmethod
from typing import List


class ParsedDocument:
    pass


class DocumentChunk:
    pass


class IDocumentService(ABC):

    @abstractmethod
    async def process_document(self, file_path: str):
        pass

    @abstractmethod
    async def chunk_document(self, text: str):
        pass