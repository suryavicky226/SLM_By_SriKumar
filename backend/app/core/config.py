"""Application configuration settings."""

from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, List, Any, Union
import os
import json


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Legal AI Chatbot"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database
    DATABASE_TYPE: str = "sqlite"  # sqlite | postgresql
    DATABASE_URL: str = "sqlite:///./data/legal_ai.db"
    
    # Vector Database
    VECTOR_DB_TYPE: str = "faiss"  # faiss | qdrant
    FAISS_INDEX_PATH: str = "./data/faiss_index"
    QDRANT_URL: Optional[str] = None
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_COLLECTION: str = "legal_documents"
    
    # Storage
    STORAGE_TYPE: str = "filesystem"  # filesystem | minio
    STORAGE_PATH: str = "./data/storage"
    MINIO_ENDPOINT: Optional[str] = None
    MINIO_ACCESS_KEY: Optional[str] = None
    MINIO_SECRET_KEY: Optional[str] = None
    MINIO_BUCKET: str = "legal-documents"
    
    # Search
    SEARCH_TYPE: str = "postgresql_fts"  # postgresql_fts | opensearch
    OPENSEARCH_URL: Optional[str] = None
    OPENSEARCH_INDEX: str = "legal_search"
    
    # LLM
    LLM_TYPE: str = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "llama3.2:3b"
    LLM_FALLBACK_MODEL: str = "phi3:mini"
    LLM_MAX_TOKENS: int = 2048
    LLM_TEMPERATURE: float = 0.7
    
    # Embeddings
    EMBEDDINGS_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDINGS_DEVICE: str = "cpu"
    EMBEDDINGS_BATCH_SIZE: int = 32
    EMBEDDINGS_DIMENSION: int = 384
    
    # Reranker
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    RERANKER_DEVICE: str = "cpu"
    
    # OCR
    OCR_ENGINE: str = "tesseract"  # tesseract | paddleocr
    TESSERACT_PATH: Optional[str] = None
    TESSERACT_LANG: str = "eng"
    
    # Cache
    CACHE_TYPE: str = "memory"  # memory | redis
    REDIS_URL: Optional[str] = None
    CACHE_TTL_EMBEDDINGS: int = 86400  # 24 hours
    CACHE_TTL_RESPONSE: int = 3600  # 1 hour
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    
    # By changing the type hint to Any, we stop Pydantic from trying to pre-parse it as JSON
    CORS_ORIGINS: Any = ["http://localhost:3000", "http://localhost:8000"]
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> List[str]:
        # If it's already an array/list structure, convert elements to string safely
        if isinstance(v, (list, set, tuple)):
            return [str(item) for item in v]
        
        # Parse logic if provided as an environment string
        if isinstance(v, str) and v.strip():
            # Check if it's formatted as a JSON array string
            if v.strip().startswith("[") and v.strip().endswith("]"):
                try:
                    parsed = json.loads(v)
                    if isinstance(parsed, list):
                        return [str(item) for item in parsed]
                except Exception:
                    pass
            
            # Treat it as a robust comma-separated list
            return [item.strip() for item in v.split(",") if item.strip()]
            
        # Fail-safe default fallback for production settings bugs
        return ["http://localhost:3000", "http://localhost:8000"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./logs/app.log"
    LOG_FORMAT: str = "json"  # json | text
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 60
    
    # Document Processing
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    
    # Parquet Data Layers
    DATA_RAW_PATH: str = "./data/raw"
    DATA_PROCESSED_PATH: str = "./data/processed"
    DATA_CURATED_PATH: str = "./data/curated"
    DATA_EMBEDDINGS_PATH: str = "./data/embeddings"
    PARQUET_BATCH_SIZE: int = 1000
    PARQUET_TEXT_COLUMN: str = "text"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


# Create settings instance
settings = Settings()

# Ensure data directories exist
os.makedirs("./data", exist_ok=True)
os.makedirs("./data/storage", exist_ok=True)
os.makedirs("./data/faiss_index", exist_ok=True)
os.makedirs("./data/raw", exist_ok=True)
os.makedirs("./data/processed", exist_ok=True)
os.makedirs("./data/curated", exist_ok=True)
os.makedirs("./data/embeddings", exist_ok=True)
os.makedirs("./logs", exist_ok=True)