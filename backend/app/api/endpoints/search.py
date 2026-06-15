"""Search endpoints."""

from fastapi import APIRouter, Depends

from app.models.search import HybridSearchRequest, HybridSearchResponse
from app.dependencies import get_rag_service
from app.services.rag import IRAGService

router = APIRouter()


@router.post("/hybrid", response_model=HybridSearchResponse)
async def hybrid_search(
    request: HybridSearchRequest,
    rag_service: IRAGService = Depends(get_rag_service)
):
    """Perform hybrid search (vector + keyword)."""
    retrieved_chunks = await rag_service.retrieve(
        query=request.query,
        top_k=request.top_k,
        filters=request.filters,
        use_reranker=request.rerank
    )
    
    results = [
        {
            "chunk_id": str(chunk.chunk_id),
            "document_id": str(chunk.document_id),
            "content": chunk.content,
            "score": chunk.score,
            "metadata": chunk.metadata
        }
        for chunk in retrieved_chunks
    ]
    
    return HybridSearchResponse(
        results=results,
        total=len(results),
        query=request.query,
        model_used="hybrid"
    )
