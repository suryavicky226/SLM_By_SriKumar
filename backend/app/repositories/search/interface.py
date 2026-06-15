from abc import ABC, abstractmethod
from typing import List, Dict, Any


class ISearchRepository(ABC):

    @abstractmethod
    async def search(
        self,
        query: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        pass