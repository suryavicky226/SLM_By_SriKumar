from abc import ABC, abstractmethod
from typing import List
from dataclasses import dataclass


@dataclass
class RerankResult:
    text: str
    score: float
    index: int


class IRerankerService(ABC):

    @abstractmethod
    async def rerank(
        self,
        query: str,
        documents: List[str],
        top_k: int = 5
    ) -> List[RerankResult]:
        pass