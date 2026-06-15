"""Hybrid RAG service implementation."""

from typing import List, Optional, Dict, Any, Union, AsyncIterator
from uuid import UUID
import asyncio

from app.services.rag.interface import (
    IRAGService,
    RetrievedChunk,
    RAGResponse
)
from app.services.llm import ILLMService
from app.services.embeddings import IEmbeddingsService
from app.services.reranker import IRerankerService
from app.repositories.vector import IVectorRepository
from app.repositories.search import ISearchRepository
from app.core.config import settings


class HybridRAGService(IRAGService):
    """Hybrid RAG service combining vector and keyword search."""
    
    def __init__(
        self,
        llm_service: ILLMService,
        embeddings_service: IEmbeddingsService,
        reranker_service: IRerankerService,
        vector_repository: IVectorRepository,
        search_repository: ISearchRepository
    ):
        self.llm_service = llm_service
        self.embeddings_service = embeddings_service
        self.reranker_service = reranker_service
        self.vector_repository = vector_repository
        self.search_repository = search_repository
        self.top_k = 5
        self.use_reranker = True
    
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        use_reranker: bool = True
    ) -> List[RetrievedChunk]:
        """Retrieve relevant chunks using hybrid search with metadata filtering."""
        self.top_k = top_k
        self.use_reranker = use_reranker
        
        # Apply metadata filtering if provided
        if filters:
            filters = self._apply_metadata_filters(filters)
        
        # Get query embedding
        query_embedding = await self.embeddings_service.embed_single(query)
        
        # Parallel vector and keyword search
        vector_results, search_results = await asyncio.gather(
            self.vector_repository.search(query_embedding, top_k * 2, filters),
            self.search_repository.search(query, top_k * 2, filters)
        )
        
        # Combine and deduplicate results
        combined_results = self._combine_results(vector_results, search_results)
        
        # Apply additional metadata filtering on results
        if filters:
            combined_results = self._filter_by_metadata(combined_results, filters)
        
        # Rerank if enabled
        if use_reranker and self.reranker_service:
            combined_results = await self._rerank_results(query, combined_results)
        
        # Return top_k results
        return combined_results[:top_k]
    
    def _apply_metadata_filters(self, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Apply metadata filtering logic for legal queries."""
        # Extract legal-specific filters
        metadata_filters = {}
        
        # Section number filter (e.g., "IPC 420")
        if "section_number" in filters:
            metadata_filters["section_number"] = filters["section_number"]
        
        # Act name filter
        if "act_name" in filters:
            metadata_filters["act_name"] = filters["act_name"]
        
        # Jurisdiction filter
        if "jurisdiction" in filters:
            metadata_filters["jurisdiction"] = filters["jurisdiction"]
        
        # Court filter
        if "court" in filters:
            metadata_filters["court"] = filters["court"]
        
        # Year filter
        if "year" in filters:
            metadata_filters["year"] = filters["year"]
        
        # Document type filter
        if "document_type" in filters:
            metadata_filters["document_type"] = filters["document_type"]
        
        # Data layer priority filter
        if "data_layer" in filters:
            metadata_filters["data_layer"] = filters["data_layer"]
        
        return metadata_filters
    
    def _filter_by_metadata(
        self,
        chunks: List[RetrievedChunk],
        filters: Dict[str, Any]
    ) -> List[RetrievedChunk]:
        """Filter chunks by metadata after retrieval."""
        filtered_chunks = []
        
        for chunk in chunks:
            match = True
            
            # Check each filter
            for key, value in filters.items():
                chunk_value = chunk.metadata.get(key)
                
                if chunk_value is None:
                    match = False
                    break
                
                # Handle different comparison types
                if isinstance(value, (list, tuple)):
                    if chunk_value not in value:
                        match = False
                        break
                elif isinstance(value, dict):
                    # Handle range filters
                    if "min" in value and chunk_value < value["min"]:
                        match = False
                        break
                    if "max" in value and chunk_value > value["max"]:
                        match = False
                        break
                else:
                    # Exact match
                    if str(chunk_value) != str(value):
                        match = False
                        break
            
            if match:
                filtered_chunks.append(chunk)
        
        return filtered_chunks
    
    def _combine_results(
        self,
        vector_results: List,
        search_results: List
    ) -> List[RetrievedChunk]:
        """Combine vector and search results with score fusion including curation priority."""
        seen_chunk_ids = set()
        combined = []
        
        # Add vector results with weighted score
        for result in vector_results:
            if result.chunk_id not in seen_chunk_ids:
                seen_chunk_ids.add(result.chunk_id)
                
                # Calculate curation priority (0.15 weight)
                curation_priority = self._calculate_curation_priority(result.metadata)
                
                # Calculate metadata match (0.15 weight)
                metadata_match = self._calculate_metadata_match(result.metadata)
                
                # Final score: semantic_similarity * 0.45 + keyword_match * 0.25 + metadata_match * 0.15 + curation_priority * 0.15
                # For vector results, semantic_similarity is the vector score
                final_score = (result.score * 0.45) + metadata_match + curation_priority
                
                combined.append(RetrievedChunk(
                    chunk_id=result.chunk_id,
                    document_id=result.document_id,
                    content=result.metadata.get('content', ''),
                    score=final_score,
                    metadata=result.metadata
                ))
        
        # Add search results with weighted score
        for result in search_results:
            if result.chunk_id not in seen_chunk_ids:
                seen_chunk_ids.add(result.chunk_id)
                
                # Calculate curation priority (0.15 weight)
                curation_priority = self._calculate_curation_priority(result.metadata)
                
                # Calculate metadata match (0.15 weight)
                metadata_match = self._calculate_metadata_match(result.metadata)
                
                # For search results, keyword_match is the search score
                final_score = (result.score * 0.25) + metadata_match + curation_priority
                
                combined.append(RetrievedChunk(
                    chunk_id=result.chunk_id,
                    document_id=result.document_id,
                    content=result.content,
                    score=final_score,
                    metadata=result.metadata
                ))
            else:
                # Update score for existing chunk (add keyword score)
                for chunk in combined:
                    if chunk.chunk_id == result.chunk_id:
                        chunk.score += result.score * 0.25
                        break
        
        # Sort by combined score
        combined.sort(key=lambda x: x.score, reverse=True)
        
        return combined
    
    def _calculate_curation_priority(self, metadata: Dict[str, Any]) -> float:
        """Calculate curation priority score (0.0 to 0.15)."""
        # Check if data is from curated layer
        data_layer = metadata.get('data_layer', 'raw')
        
        if data_layer == 'curated':
            return 0.15  # Highest priority
        elif data_layer == 'processed':
            return 0.075  # Medium priority
        else:
            return 0.0  # Raw data has no curation priority
    
    def _calculate_metadata_match(self, metadata: Dict[str, Any]) -> float:
        """Calculate metadata match score (0.0 to 0.15)."""
        score = 0.0
        
        # Check for important legal metadata
        if metadata.get('section_number'):
            score += 0.05
        if metadata.get('act_name'):
            score += 0.05
        if metadata.get('jurisdiction'):
            score += 0.03
        if metadata.get('court'):
            score += 0.02
        
        return min(score, 0.15)  # Cap at 0.15
    
    async def _rerank_results(
        self,
        query: str,
        chunks: List[RetrievedChunk]
    ) -> List[RetrievedChunk]:
        """Rerank results using cross-encoder."""
        documents = [chunk.content for chunk in chunks]
        rerank_results = await self.reranker_service.rerank(query, documents)
        
        # Update chunk scores based on reranking
        reranked_chunks = []
        for rerank_result in rerank_results:
            original_chunk = chunks[rerank_result.index]
            reranked_chunks.append(RetrievedChunk(
                chunk_id=original_chunk.chunk_id,
                document_id=original_chunk.document_id,
                content=original_chunk.content,
                score=rerank_result.score,
                metadata=original_chunk.metadata
            ))
        
        return reranked_chunks
    
    async def generate(
        self,
        query: str,
        context_documents: Optional[List[UUID]] = None,
        stream: bool = False
    ) -> Union[RAGResponse, AsyncIterator[str]]:
        """Generate answer using RAG."""
        # Retrieve relevant chunks
        retrieved_chunks = await self.retrieve(query, self.top_k, self.use_reranker)
        
        # Build context
        context = self._build_context(retrieved_chunks)
        
        # Build prompt
        prompt = self._build_prompt(query, context)
        
        # Generate response
        if stream:
            return self._stream_response(prompt, retrieved_chunks)
        else:
            response_text = await self.llm_service.generate(prompt, context=None, stream=False)
            return RAGResponse(
                answer=response_text,
                citations=self._build_citations(retrieved_chunks),
                retrieved_chunks=retrieved_chunks,
                model_used=self.llm_service.get_current_model()
            )
    
    async def retrieve_and_generate(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        stream: bool = False
    ) -> Union[RAGResponse, AsyncIterator[str]]:
        """Retrieve and generate in one call."""
        self.top_k = top_k
        return await self.generate(query, filters=filters, stream=stream)
    
    def _build_context(self, chunks: List[RetrievedChunk]) -> str:
        """Build context string from retrieved chunks."""
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(f"[Source {i}] {chunk.content}")
        
        return "\n\n".join(context_parts)
    
    def _build_prompt(self, query: str, context: str) -> str:
        """Build prompt for LLM."""
        prompt = f"""You are a legal AI assistant. Use the following context to answer the user's question. If the context doesn't contain enough information, say so.

Context:
{context}

Question: {query}

Answer:"""
        return prompt
    
    def _build_citations(self, chunks: List[RetrievedChunk]) -> List[Dict[str, Any]]:
        """Build citations from retrieved chunks."""
        citations = []
        for i, chunk in enumerate(chunks, 1):
            citations.append({
                "source": i,
                "chunk_id": str(chunk.chunk_id),
                "document_id": str(chunk.document_id),
                "score": chunk.score
            })
        return citations
    
    async def _stream_response(
        self,
        prompt: str,
        retrieved_chunks: List[RetrievedChunk]
    ) -> AsyncIterator[str]:
        """Stream response from LLM."""
        stream = await self.llm_service.generate(prompt, context=None, stream=True)
        
        full_response = ""
        async for chunk in stream:
            full_response += chunk
            yield chunk
        
        # Send final response with citations
        yield "\n\n**Sources:**\n"
        for i, chunk in enumerate(retrieved_chunks, 1):
            yield f"{i}. Document {chunk.document_id} (Score: {chunk.score:.2f})\n"
    
    async def health_check(self) -> bool:
        """Check RAG service health."""
        checks = await asyncio.gather(
            self.llm_service.health_check(),
            self.embeddings_service.health_check(),
            self.vector_repository.health_check(),
            self.search_repository.health_check(),
            return_exceptions=True
        )
        
        return all(isinstance(check, bool) and check for check in checks)
