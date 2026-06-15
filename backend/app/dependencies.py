"""Dependency injection for FastAPI."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from uuid import UUID

from app.core.security import verify_token
from app.core.config import settings
from app.repositories.database import SQLiteDatabaseRepository
from app.repositories.vector import IVectorRepository
from typing import Any
from app.repositories.storage import FilesystemStorageRepository
from app.repositories.search import PostgreSQLFTSSearchRepository
from app.services.llm import OllamaLLMService
from app.services.embeddings import SentenceTransformersEmbeddingsService
from app.services.reranker import CrossEncoderRerankerService
from app.services.rag import HybridRAGService
from app.services.document import DocumentService
from app.services.workflow import WorkflowService
from app.adapters.ocr import TesseractOCRAdapter
from app.adapters.vector import FAISSVectorRepository

# Security
security = HTTPBearer()

# Singletons
_db_repository: Optional[SQLiteDatabaseRepository] = None
_vector_repository: Optional[Any] = None
_storage_repository: Optional[FilesystemStorageRepository] = None
_search_repository: Optional[PostgreSQLFTSSearchRepository] = None
_llm_service: Optional[OllamaLLMService] = None
_embeddings_service: Optional[SentenceTransformersEmbeddingsService] = None
_reranker_service: Optional[CrossEncoderRerankerService] = None
_rag_service: Optional[HybridRAGService] = None
_document_service: Optional[DocumentService] = None
_workflow_service: Optional[WorkflowService] = None
_ocr_adapter: Optional[TesseractOCRAdapter] = None


def get_database_repository() -> SQLiteDatabaseRepository:
    """Get database repository instance."""
    global _db_repository
    if _db_repository is None:
        _db_repository = SQLiteDatabaseRepository(settings.DATABASE_URL)
    return _db_repository


def get_vector_repository():
    """Get vector repository instance."""
    return FAISSVectorRepository(
        index_path="data/faiss.index",
        dimension=384
    )


def get_storage_repository() -> FilesystemStorageRepository:
    """Get storage repository instance."""
    global _storage_repository
    if _storage_repository is None:
        _storage_repository = FilesystemStorageRepository(settings.STORAGE_PATH)
    return _storage_repository


def get_search_repository() -> PostgreSQLFTSSearchRepository:
    """Get search repository instance."""
    global _search_repository
    if _search_repository is None:
        _search_repository = PostgreSQLFTSSearchRepository(settings.DATABASE_URL)
    return _search_repository


def get_llm_service() -> OllamaLLMService:
    """Get LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = OllamaLLMService()
    return _llm_service


def get_embeddings_service() -> SentenceTransformersEmbeddingsService:
    """Get embeddings service instance."""
    global _embeddings_service
    if _embeddings_service is None:
        _embeddings_service = SentenceTransformersEmbeddingsService()
    return _embeddings_service


def get_reranker_service() -> CrossEncoderRerankerService:
    """Get reranker service instance."""
    global _reranker_service
    if _reranker_service is None:
        _reranker_service = CrossEncoderRerankerService()
    return _reranker_service


def get_rag_service() -> HybridRAGService:
    """Get RAG service instance."""
    global _rag_service
    if _rag_service is None:
        _rag_service = HybridRAGService(
            llm_service=get_llm_service(),
            embeddings_service=get_embeddings_service(),
            reranker_service=get_reranker_service(),
            vector_repository=get_vector_repository(),
            search_repository=get_search_repository()
        )
    return _rag_service


def get_document_service() -> DocumentService:
    """Get document service instance."""
    global _document_service
    if _document_service is None:
        _document_service = DocumentService(
            embeddings_service=get_embeddings_service(),
            vector_repository=get_vector_repository(),
            search_repository=get_search_repository(),
            database_repository=get_database_repository(),
            ocr_adapter=get_ocr_adapter()
        )
    return _document_service


def get_workflow_service() -> WorkflowService:
    """Get workflow service instance."""
    global _workflow_service
    if _workflow_service is None:
        _workflow_service = WorkflowService(
            rag_service=get_rag_service(),
            llm_service=get_llm_service()
        )
    return _workflow_service


def get_ocr_adapter() -> TesseractOCRAdapter:
    """Get OCR adapter instance."""
    global _ocr_adapter
    if _ocr_adapter is None:
        _ocr_adapter = TesseractOCRAdapter(
            settings.TESSERACT_PATH,
            settings.TESSERACT_LANG
        )
    return _ocr_adapter


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Get current user from JWT token."""
    try:
        payload = verify_token(credentials.credentials, "access")
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        return {"user_id": UUID(user_id), "email": payload.get("email")}
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
) -> Optional[dict]:
    """Get current user from JWT token (optional)."""
    if credentials is None:
        return None
    try:
        payload = verify_token(credentials.credentials, "access")
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return {"user_id": UUID(user_id), "email": payload.get("email")}
    except Exception:
        return None
