"""LLM service interface for abstracting LLM operations."""

from abc import ABC, abstractmethod
from typing import Union, AsyncIterator, Optional, Dict, Any


class ILLMService(ABC):
    """Abstract base class for LLM operations."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        stream: bool = False,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Union[str, AsyncIterator[str]]:
        """Generate text from the LLM.
        
        Args:
            prompt: The input prompt
            context: Optional context to include
            stream: Whether to stream the response
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            String if stream=False, AsyncIterator if stream=True
        """
        pass

    @abstractmethod
    async def generate_with_chat_history(
        self,
        messages: list,
        stream: bool = False,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Union[str, AsyncIterator[str]]:
        """Generate text with chat history.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            stream: Whether to stream the response
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            String if stream=False, AsyncIterator if stream=True
        """
        pass

    @abstractmethod
    async def switch_model(self, model_name: str) -> bool:
        """Switch to a different model."""
        pass

    @abstractmethod
    def get_current_model(self) -> str:
        """Get the currently active model name."""
        pass

    @abstractmethod
    def get_available_models(self) -> list:
        """Get list of available models."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check LLM service health."""
        pass
