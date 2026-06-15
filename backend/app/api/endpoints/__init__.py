"""API endpoints."""

from .auth import router as auth_router
from .chat import router as chat_router
from .documents import router as documents_router
from .search import router as search_router
from .parquet import router as parquet_router

__all__ = ["auth_router", "chat_router", "documents_router", "search_router", "parquet_router"]
