from abc import ABC, abstractmethod
from typing import List
from pydantic import BaseModel


class RetrievedChunk(BaseModel):
    content: str
    source: str
    score: float


class RAGResponse(BaseModel):
    answer: str
    chunks: List[RetrievedChunk]


class IRAGService(ABC):

    @abstractmethod
    async def retrieve(self, query: str):
        pass

    @abstractmethod
    async def generate_response(self, query: str):
        pass