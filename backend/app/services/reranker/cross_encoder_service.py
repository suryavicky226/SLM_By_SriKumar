"""Cross-encoder reranker service implementation."""

import asyncio
from typing import List, Optional
from sentence_transformers import CrossEncoder
import numpy as np

from .interface import IRerankerService, RerankResult
from app.core.config import settings


class CrossEncoderRerankerService(IRerankerService):
    """Cross-encoder implementation of reranker service."""
    
    def __init__(
        self,
        model_name: str = None,
        device: str = None
    ):
        self.model_name = model_name or settings.RERANKER_MODEL
        self.device = device or settings.RERANKER_DEVICE
        self._model = None
        self._lock = asyncio.Lock()
    
    def _load_model(self):
        """Load the model (lazy loading)."""
        if self._model is None:
            self._model = CrossEncoder(
                self.model_name,
                device=self.device
            )
    
    async def rerank(
        self,
        query: str,
        documents: List[str],
        top_k: Optional[int] = None
    ) -> List[RerankResult]:
        """Rerank documents based on query relevance."""
        async with self._lock:
            self._load_model()
        
        # Prepare query-document pairs
        pairs = [[query, doc] for doc in documents]
        
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        scores = await loop.run_in_executor(
            None,
            self._model.predict,
            pairs
        )
        
        # Create results with scores
        results = [
            RerankResult(
                index=i,
                score=float(score),
                document=documents[i]
            )
            for i, score in enumerate(scores)
        ]
        
        # Sort by score (descending)
        results.sort(key=lambda x: x.score, reverse=True)
        
        # Apply top_k limit
        if top_k is not None:
            results = results[:top_k]
        
        return results
    
    def get_model_name(self) -> str:
        """Get the current model name."""
        return self.model_name
    
    async def health_check(self) -> bool:
        """Check reranker service health."""
        try:
            async with self._lock:
                self._load_model()
            return self._model is not None
        except Exception:
            return False
