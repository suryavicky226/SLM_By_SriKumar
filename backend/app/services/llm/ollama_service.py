"""Ollama LLM service implementation."""

import httpx
import json
from typing import Union, AsyncIterator, Optional
import asyncio

from .interface import ILLMService
from app.core.config import settings

class OllamaLLMService(ILLMService):
    """Ollama implementation of LLM service."""
    
    def __init__(
        self,
        base_url: str = None,
        model: str = None,
        fallback_model: str = None
    ):
        self.base_url = base_url or settings.OLLAMA_BASE_URL
        self.model = model or settings.LLM_MODEL
        self.fallback_model = fallback_model or settings.LLM_FALLBACK_MODEL
        self.current_model = self.model
        self.max_tokens = settings.LLM_MAX_TOKENS
        self.temperature = settings.LLM_TEMPERATURE
        self._client = None
    
    def _get_client(self):
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=120.0)
        return self._client
    
    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        stream: bool = False,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Union[str, AsyncIterator[str]]:
        """Generate text from the LLM."""
        client = self._get_client()
        
        # Build full prompt with context
        full_prompt = prompt
        if context:
            full_prompt = f"Context:\n{context}\n\nQuestion:\n{prompt}"
        
        payload = {
            "model": self.current_model,
            "prompt": full_prompt,
            "stream": stream,
            "options": {
                "num_predict": max_tokens or self.max_tokens,
                "temperature": temperature if temperature is not None else self.temperature
            }
        }
        
        if stream:
            return self._stream_generate(client, payload)
        else:
            return await self._sync_generate(client, payload)
    
    async def _sync_generate(self, client: httpx.AsyncClient, payload: dict) -> str:
        """Synchronous generation."""
        try:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
        except Exception as e:
            # Try fallback model
            if self.current_model != self.fallback_model:
                self.current_model = self.fallback_model
                payload["model"] = self.current_model
                try:
                    response = await client.post(
                        f"{self.base_url}/api/generate",
                        json=payload
                    )
                    response.raise_for_status()
                    data = response.json()
                    return data.get("response", "")
                except Exception:
                    pass
            raise RuntimeError(f"LLM generation failed: {e}")
    
    async def _stream_generate(self, client: httpx.AsyncClient, payload: dict) -> AsyncIterator[str]:
        """Streaming generation."""
        try:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/generate",
                json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            chunk = data.get("response", "")
                            if chunk:
                                yield chunk
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            # Try fallback model
            if self.current_model != self.fallback_model:
                self.current_model = self.fallback_model
                payload["model"] = self.current_model
                try:
                    async with client.stream(
                        "POST",
                        f"{self.base_url}/api/generate",
                        json=payload
                    ) as response:
                        response.raise_for_status()
                        async for line in response.aiter_lines():
                            if line:
                                try:
                                    data = json.loads(line)
                                    chunk = data.get("response", "")
                                    if chunk:
                                        yield chunk
                                except json.JSONDecodeError:
                                    continue
                except Exception:
                    pass
            raise RuntimeError(f"LLM streaming failed: {e}")
    
    async def generate_with_chat_history(
        self,
        messages: list,
        stream: bool = False,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Union[str, AsyncIterator[str]]:
        """Generate text with chat history."""
        client = self._get_client()
        
        payload = {
            "model": self.current_model,
            "messages": messages,
            "stream": stream,
            "options": {
                "num_predict": max_tokens or self.max_tokens,
                "temperature": temperature if temperature is not None else self.temperature
            }
        }
        
        if stream:
            return self._stream_chat(client, payload)
        else:
            return await self._sync_chat(client, payload)
    
    async def _sync_chat(self, client: httpx.AsyncClient, payload: dict) -> str:
        """Synchronous chat generation."""
        try:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "")
        except Exception as e:
            if self.current_model != self.fallback_model:
                self.current_model = self.fallback_model
                payload["model"] = self.current_model
                try:
                    response = await client.post(
                        f"{self.base_url}/api/chat",
                        json=payload
                    )
                    response.raise_for_status()
                    data = response.json()
                    return data.get("message", {}).get("content", "")
                except Exception:
                    pass
            raise RuntimeError(f"LLM chat failed: {e}")
    
    async def _stream_chat(self, client: httpx.AsyncClient, payload: dict) -> AsyncIterator[str]:
        """Streaming chat generation."""
        try:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            chunk = data.get("message", {}).get("content", "")
                            if chunk:
                                yield chunk
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            if self.current_model != self.fallback_model:
                self.current_model = self.fallback_model
                payload["model"] = self.current_model
                try:
                    async with client.stream(
                        "POST",
                        f"{self.base_url}/api/chat",
                        json=payload
                    ) as response:
                        response.raise_for_status()
                        async for line in response.aiter_lines():
                            if line:
                                try:
                                    data = json.loads(line)
                                    chunk = data.get("message", {}).get("content", "")
                                    if chunk:
                                        yield chunk
                                except json.JSONDecodeError:
                                    continue
                except Exception:
                    pass
            raise RuntimeError(f"LLM chat streaming failed: {e}")
    
    async def switch_model(self, model_name: str) -> bool:
        """Switch to a different model."""
        # Verify model exists
        client = self._get_client()
        try:
            response = await client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            models = response.json().get("models", [])
            model_names = [m.get("name") for m in models]
            
            if model_name in model_names:
                self.current_model = model_name
                return True
            return False
        except Exception:
            return False
    
    def get_current_model(self) -> str:
        """Get the currently active model name."""
        return self.current_model
    
    def get_available_models(self) -> list:
        """Get list of available models."""
        # This is a synchronous method, but we need async
        # For simplicity, return empty list - should be called via async method
        return []
    
    async def get_available_models_async(self) -> list:
        """Get list of available models (async version)."""
        client = self._get_client()
        try:
            response = await client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            models = response.json().get("models", [])
            return [m.get("name") for m in models]
        except Exception:
            return []
    
    async def health_check(self) -> bool:
        """Check LLM service health."""
        client = self._get_client()
        try:
            response = await client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception:
            return False
    
    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
