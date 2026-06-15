"""API v1 router."""

from fastapi import APIRouter
from app.api.endpoints import auth_router, chat_router, documents_router, search_router, parquet_router
from app.core.config import settings

api_router = APIRouter(prefix=settings.API_V1_PREFIX)

# Include routers
api_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_router.include_router(chat_router, prefix="/chat", tags=["Chat"])
api_router.include_router(documents_router, prefix="/documents", tags=["Documents"])
api_router.include_router(search_router, prefix="/search", tags=["Search"])
api_router.include_router(parquet_router, prefix="/parquet", tags=["Parquet Data"])
