from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional, Union


class ILLMService(ABC):

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        stream: bool = False,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Union[str, AsyncIterator[str]]:
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        pass