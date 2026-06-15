# Low-Level Design (LLD) - Legal AI Chatbot Platform

## 1. Database Schema Design

### 1.1 SQLite/PostgreSQL Schema

```sql
-- Users Table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) DEFAULT 'user',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sessions Table
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    refresh_token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Documents Table
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_size INTEGER,
    mime_type VARCHAR(100),
    document_type VARCHAR(50),
    page_count INTEGER,
    status VARCHAR(50) DEFAULT 'processing',
    indexed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Document Chunks Table
CREATE TABLE document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Conversations Table
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Messages Table
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    citations JSONB,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Search Index (PostgreSQL FTS)
CREATE TABLE search_index (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_id UUID REFERENCES document_chunks(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    tsvector_content TSVECTOR,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_documents_user_id ON documents(user_id);
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_document_chunks_document_id ON document_chunks(document_id);
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_search_index_tsvector ON search_index USING GIN(tsvector_content);
CREATE INDEX idx_search_index_document_id ON search_index(document_id);

-- Trigger for automatic FTS update
CREATE OR REPLACE FUNCTION search_index_update_trigger() RETURNS trigger AS $$
BEGIN
    NEW.tsvector_content := to_tsvector('english', NEW.content);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER search_index_trigger
    BEFORE INSERT OR UPDATE ON search_index
    FOR EACH ROW
    EXECUTE FUNCTION search_index_update_trigger();
```

### 1.2 FAISS Vector Index Structure

```python
# FAISS Index Configuration
INDEX_CONFIG = {
    "index_type": "IndexHNSWFlat",  # Hierarchical Navigable Small World
    "dimension": 384,  # bge-small-en-v1.5 dimension
    "M": 16,  # Number of connections per node
    "efConstruction": 64,  # Build-time search parameter
    "efSearch": 32,  # Runtime search parameter
}

# Index Structure
# - Main index: Document embeddings
# - Metadata: Stored separately in SQLite/PostgreSQL
# - ID mapping: FAISS internal ID <-> Document chunk UUID
```

---

## 2. API Design

### 2.1 REST API Endpoints

#### Authentication

```
POST /api/v1/auth/register
Request: { email, password, full_name }
Response: { user_id, email, role }

POST /api/v1/auth/login
Request: { email, password }
Response: { access_token, refresh_token, user }

POST /api/v1/auth/refresh
Request: { refresh_token }
Response: { access_token }

POST /api/v1/auth/logout
Request: { refresh_token }
Response: { message }
```

#### Chat

```
POST /api/v1/chat/completions
Request: { 
    conversation_id (optional),
    message,
    context_documents (optional),
    stream (boolean)
}
Response: { 
    message_id,
    content,
    citations,
    model_used
}

GET /api/v1/chat/conversations
Response: [{ id, title, created_at, updated_at }]

GET /api/v1/chat/conversations/{id}
Response: { id, title, messages: [...] }

DELETE /api/v1/chat/conversations/{id}
Response: { message }
```

#### Documents

```
POST /api/v1/documents/upload
Request: multipart/form-data with file
Response: { document_id, status, title }

GET /api/v1/documents
Query: page, limit, status, search
Response: { documents: [...], total, page, limit }

GET /api/v1/documents/{id}
Response: { id, title, filename, status, chunks_count, ... }

DELETE /api/v1/documents/{id}
Response: { message }

GET /api/v1/documents/{id}/chunks
Response: { chunks: [...] }
```

#### Search

```
POST /api/v1/search/hybrid
Request: { 
    query,
    top_k (default: 5),
    rerank (boolean),
    filters (optional)
}
Response: { 
    results: [{
        chunk_id,
        document_id,
        content,
        score,
        metadata
    }]
}

POST /api/v1/search/semantic
Request: { query, top_k }
Response: { results: [...] }

POST /api/v1/search/keyword
Request: { query, top_k }
Response: { results: [...] }
```

#### Admin

```
GET /api/v1/admin/stats
Response: { 
    total_users,
    total_documents,
    total_conversations,
    system_health
 }

GET /api/v1/admin/users
Response: { users: [...] }

PUT /api/v1/admin/users/{id}/role
Request: { role }
Response: { message }
```

### 2.2 WebSocket Events

```javascript
// Client → Server
{
  event: "chat_message",
  data: {
    conversation_id,
    message,
    stream: true
  }
}

// Server → Client (streaming)
{
  event: "chat_chunk",
  data: {
    chunk,
    done: false
  }
}

// Server → Client (complete)
{
  event: "chat_complete",
  data: {
    message_id,
    content,
    citations
  }
}

// Server → Client (error)
{
  event: "error",
  data: {
    error_code,
    message
  }
}
```

---

## 3. Class Diagrams

### 3.1 Repository Layer

```python
# Base Repository Interface
class IRepository(ABC):
    @abstractmethod
    async def create(self, entity: Any) -> Any:
        pass
    
    @abstractmethod
    async def get(self, id: UUID) -> Optional[Any]:
        pass
    
    @abstractmethod
    async def update(self, id: UUID, entity: Any) -> Any:
        pass
    
    @abstractmethod
    async def delete(self, id: UUID) -> bool:
        pass

# Database Repository
class IDatabaseRepository(IRepository):
    @abstractmethod
    async def get_user_by_email(self, email: str) -> Optional[User]:
        pass
    
    @abstractmethod
    async def create_user(self, user: UserCreate) -> User:
        pass
    
    @abstractmethod
    async def get_conversation_messages(
        self, conversation_id: UUID
    ) -> List[Message]:
        pass

# Vector Repository
class IVectorRepository(ABC):
    @abstractmethod
    async def insert(
        self, 
        vectors: List[np.ndarray], 
        ids: List[UUID],
        metadata: List[Dict]
    ) -> bool:
        pass
    
    @abstractmethod
    async def search(
        self, 
        query_vector: np.ndarray, 
        top_k: int = 5
    ) -> List[VectorSearchResult]:
        pass
    
    @abstractmethod
    async def delete(self, ids: List[UUID]) -> bool:
        pass

# Storage Repository
class IStorageRepository(ABC):
    @abstractmethod
    async def upload(
        self, 
        file_path: str, 
        content: bytes,
        metadata: Dict
    ) -> str:
        pass
    
    @abstractmethod
    async def download(self, file_path: str) -> bytes:
        pass
    
    @abstractmethod
    async def delete(self, file_path: str) -> bool:
        pass

# Search Repository
class ISearchRepository(ABC):
    @abstractmethod
    async def index(
        self, 
        document_id: UUID, 
        chunk_id: UUID, 
        content: str
    ) -> bool:
        pass
    
    @abstractmethod
    async def search(
        self, 
        query: str, 
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        pass
    
    @abstractmethod
    async def delete(self, document_id: UUID) -> bool:
        pass
```

### 3.2 Service Layer

```python
# LLM Service
class ILLMService(ABC):
    @abstractmethod
    async def generate(
        self, 
        prompt: str, 
        context: Optional[str] = None,
        stream: bool = False
    ) -> Union[str, AsyncIterator[str]]:
        pass
    
    @abstractmethod
    async def switch_model(self, model_name: str) -> bool:
        pass
    
    @abstractmethod
    def get_current_model(self) -> str:
        pass

# Embeddings Service
class IEmbeddingsService(ABC):
    @abstractmethod
    async def embed(self, texts: List[str]) -> List[np.ndarray]:
        pass
    
    @abstractmethod
    async def embed_single(self, text: str) -> np.ndarray:
        pass
    
    @abstractmethod
    def get_dimension(self) -> int:
        pass

# Reranker Service
class IRerankerService(ABC):
    @abstractmethod
    async def rerank(
        self, 
        query: str, 
        documents: List[str],
        top_k: int = 5
    ) -> List[RerankResult]:
        pass

# RAG Service
class IRAGService(ABC):
    @abstractmethod
    async def retrieve(
        self, 
        query: str, 
        top_k: int = 5,
        filters: Optional[Dict] = None
    ) -> List[RetrievedChunk]:
        pass
    
    @abstractmethod
    async def generate(
        self, 
        query: str, 
        context: Optional[str] = None,
        stream: bool = False
    ) -> Union[str, AsyncIterator[str]]:
        pass

# Document Service
class IDocumentService(ABC):
    @abstractmethod
    async def parse(
        self, 
        file_path: str, 
        mime_type: str
    ) -> ParsedDocument:
        pass
    
    @abstractmethod
    async def chunk(
        self, 
        content: str, 
        chunk_size: int = 512,
        overlap: int = 50
    ) -> List[str]:
        pass
    
    @abstractmethod
    async def index(
        self, 
        document_id: UUID,
        chunks: List[str]
    ) -> bool:
        pass
```

### 3.3 Adapter Layer

```python
# FAISS Adapter
class FAISSVectorRepository(IVectorRepository):
    def __init__(self, config: FAISSConfig):
        self.index = faiss.IndexHNSWFlat(
            config.dimension, 
            config.M
        )
        self.id_mapping = {}  # internal_id -> UUID
    
    async def insert(
        self, 
        vectors: List[np.ndarray], 
        ids: List[UUID],
        metadata: List[Dict]
    ) -> bool:
        # Implementation
    
    async def search(
        self, 
        query_vector: np.ndarray, 
        top_k: int = 5
    ) -> List[VectorSearchResult]:
        # Implementation

# Qdrant Adapter (Future)
class QdrantVectorRepository(IVectorRepository):
    def __init__(self, config: QdrantConfig):
        self.client = QdrantClient(...)
    
    async def insert(...) -> bool:
        # Implementation
    
    async def search(...) -> List[VectorSearchResult]:
        # Implementation

# Filesystem Adapter
class FilesystemStorageRepository(IStorageRepository):
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
    
    async def upload(
        self, 
        file_path: str, 
        content: bytes,
        metadata: Dict
    ) -> str:
        # Implementation

# MinIO Adapter (Future)
class MinIOStorageRepository(IStorageRepository):
    def __init__(self, config: MinIOConfig):
        self.client = MinIO(...)
    
    async def upload(...) -> str:
        # Implementation
```

---

## 4. Data Models

### 4.1 Pydantic Models

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

# User Models
class UserBase(BaseModel):
    email: str
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: UUID
    role: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Document Models
class DocumentBase(BaseModel):
    title: str
    filename: str
    document_type: Optional[str] = None

class DocumentCreate(DocumentBase):
    pass

class Document(DocumentBase):
    id: UUID
    user_id: UUID
    file_path: str
    file_size: Optional[int]
    mime_type: Optional[str]
    page_count: Optional[int]
    status: str
    indexed_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True

# Chat Models
class MessageCreate(BaseModel):
    conversation_id: Optional[UUID] = None
    message: str
    context_documents: Optional[List[UUID]] = None
    stream: bool = False

class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    citations: Optional[List[Dict[str, Any]]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

# Search Models
class HybridSearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=20)
    rerank: bool = True
    filters: Optional[Dict[str, Any]] = None

class SearchResult(BaseModel):
    chunk_id: UUID
    document_id: UUID
    content: str
    score: float
    metadata: Optional[Dict[str, Any]] = None
```

---

## 5. Configuration Management

### 5.1 Configuration Structure

```python
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Legal AI Chatbot"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database
    DATABASE_TYPE: str = "sqlite"  # sqlite | postgresql
    DATABASE_URL: str = "sqlite:///./legal_ai.db"
    
    # Vector Database
    VECTOR_DB_TYPE: str = "faiss"  # faiss | qdrant
    FAISS_INDEX_PATH: str = "./data/faiss_index"
    QDRANT_URL: Optional[str] = None
    QDRANT_API_KEY: Optional[str] = None
    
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
    
    # LLM
    LLM_TYPE: str = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "llama3.2:3b"
    LLM_FALLBACK_MODEL: str = "phi3:mini"
    LLM_MAX_TOKENS: int = 2048
    LLM_TEMPERATURE: float = 0.7
    
    # Embeddings
    EMBEDDINGS_MODEL: str = "bge-small-en-v1.5"
    EMBEDDINGS_DEVICE: str = "cpu"
    EMBEDDINGS_BATCH_SIZE: int = 32
    
    # Reranker
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    RERANKER_DEVICE: str = "cpu"
    
    # OCR
    OCR_ENGINE: str = "tesseract"  # tesseract | paddleocr
    TESSERACT_PATH: Optional[str] = None
    
    # Cache
    CACHE_TYPE: str = "memory"  # memory | redis
    REDIS_URL: Optional[str] = None
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./logs/app.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

---

## 6. Error Handling

### 6.1 Exception Hierarchy

```python
class BaseAppException(Exception):
    """Base exception for application errors"""
    def __init__(self, message: str, error_code: str = None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

class AuthenticationError(BaseAppException):
    """Authentication failed"""
    pass

class AuthorizationError(BaseAppException):
    """Authorization failed"""
    pass

class DocumentNotFoundError(BaseAppException):
    """Document not found"""
    pass

class DocumentProcessingError(BaseAppException):
    """Document processing failed"""
    pass

class VectorIndexError(BaseAppException):
    """Vector index operation failed"""
    pass

class LLMServiceError(BaseAppException):
    """LLM service error"""
    pass

class EmbeddingsError(BaseAppException):
    """Embeddings generation error"""
    pass

class SearchError(BaseAppException):
    """Search operation failed"""
    pass

class StorageError(BaseAppException):
    """Storage operation failed"""
    pass

class RateLimitError(BaseAppException):
    """Rate limit exceeded"""
    pass
```

### 6.2 Error Response Format

```python
{
    "error": {
        "code": "DOCUMENT_NOT_FOUND",
        "message": "Document with ID xxx not found",
        "details": {
            "document_id": "xxx"
        },
        "timestamp": "2024-01-01T00:00:00Z"
    }
}
```

---

## 7. Caching Strategy

### 7.1 Cache Keys

```python
class CacheKeys:
    # Embeddings cache
    EMBEDDING_PREFIX = "embed:"
    
    # Response cache
    RESPONSE_PREFIX = "resp:"
    
    # Session cache
    SESSION_PREFIX = "sess:"
    
    # Document cache
    DOCUMENT_PREFIX = "doc:"
    
    @staticmethod
    def embedding(text_hash: str) -> str:
        return f"{CacheKeys.EMBEDDING_PREFIX}{text_hash}"
    
    @staticmethod
    def response(conversation_id: UUID, message_hash: str) -> str:
        return f"{CacheKeys.RESPONSE_PREFIX}{conversation_id}:{message_hash}"
    
    @staticmethod
    def session(session_token: str) -> str:
        return f"{CacheKeys.SESSION_PREFIX}{session_token}"
    
    @staticmethod
    def document(document_id: UUID) -> str:
        return f"{CacheKeys.DOCUMENT_PREFIX}{document_id}"
```

### 7.2 Cache TTL

```python
CACHE_TTL = {
    "embeddings": 86400,  # 24 hours
    "response": 3600,     # 1 hour
    "session": 604800,    # 7 days
    "document": 3600,     # 1 hour
}
```

---

## 8. Background Tasks

### 8.1 Task Types

```python
from enum import Enum

class TaskType(Enum):
    DOCUMENT_INDEXING = "document_indexing"
    EMBEDDING_GENERATION = "embedding_generation"
    VECTOR_INDEXING = "vector_indexing"
    SEARCH_INDEXING = "search_indexing"
    OCR_PROCESSING = "ocr_processing"

class TaskStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
```

### 8.2 Task Queue Implementation

```python
import asyncio
from typing import Callable, Any

class BackgroundTaskQueue:
    def __init__(self):
        self.queue = asyncio.Queue()
        self.workers = []
    
    async def add_task(
        self, 
        task_type: TaskType, 
        task_func: Callable,
        *args, 
        **kwargs
    ):
        await self.queue.put((task_type, task_func, args, kwargs))
    
    async def worker(self, worker_id: int):
        while True:
            task_type, task_func, args, kwargs = await self.queue.get()
            try:
                await task_func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Task failed: {e}")
            finally:
                self.queue.task_done()
    
    async def start(self, num_workers: int = 2):
        for i in range(num_workers):
            worker = asyncio.create_task(self.worker(i))
            self.workers.append(worker)
    
    async def stop(self):
        await self.queue.join()
        for worker in self.workers:
            worker.cancel()
```

---

## 9. Logging Configuration

### 9.1 Logging Setup

```python
import logging
import json
from logging.handlers import RotatingFileHandler
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_data)

def setup_logging(settings: Settings):
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JSONFormatter())
    logger.addHandler(console_handler)
    
    # File handler with rotation
    file_handler = RotatingFileHandler(
        settings.LOG_FILE,
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)
    
    return logger
```

---

## 10. Performance Optimization

### 10.1 Memory Management

```python
# Lazy loading for large models
class LazyModelLoader:
    def __init__(self, model_path: str):
        self.model_path = model_path
        self._model = None
    
    @property
    def model(self):
        if self._model is None:
            self._model = self._load_model()
        return self._model
    
    def _load_model(self):
        # Load model only when first accessed
        pass
    
    def unload(self):
        # Unload model to free memory
        if self._model is not None:
            del self._model
            self._model = None
            import gc
            gc.collect()
```

### 10.2 Batch Processing

```python
async def batch_embed(
    texts: List[str], 
    batch_size: int = 32
) -> List[np.ndarray]:
    """Process embeddings in batches to manage memory"""
    embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        batch_embeddings = await embeddings_service.embed(batch)
        embeddings.extend(batch_embeddings)
        
        # Force garbage collection between batches
        if i > 0 and i % (batch_size * 10) == 0:
            import gc
            gc.collect()
    
    return embeddings
```

### 10.3 Connection Pooling

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

class DatabaseManager:
    def __init__(self, database_url: str):
        self.engine = create_async_engine(
            database_url,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
            echo=False
        )
        self.async_session = sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
    
    async def get_session(self) -> AsyncSession:
        async with self.async_session() as session:
            yield session
```

---

## 11. Security Implementation

### 11.1 Password Hashing

```python
import bcrypt
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
```

### 11.2 JWT Token Generation

```python
from jose import JWTError, jwt
from datetime import datetime, timedelta

def create_access_token(
    data: dict, 
    expires_delta: Optional[timedelta] = None
) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.SECRET_KEY, 
        algorithm=settings.ALGORITHM
    )
    return encoded_jwt

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token, 
            settings.SECRET_KEY, 
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        raise AuthenticationError("Invalid token")
```

### 11.3 Rate Limiting

```python
from collections import defaultdict
from datetime import datetime, timedelta
import asyncio

class RateLimiter:
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.requests = defaultdict(list)
        self.lock = asyncio.Lock()
    
    async def is_allowed(self, identifier: str) -> bool:
        async with self.lock:
            now = datetime.utcnow()
            minute_ago = now - timedelta(minutes=1)
            
            # Clean old requests
            self.requests[identifier] = [
                req_time for req_time in self.requests[identifier]
                if req_time > minute_ago
            ]
            
            # Check if under limit
            if len(self.requests[identifier]) < self.requests_per_minute:
                self.requests[identifier].append(now)
                return True
            
            return False
```

---

## 12. Testing Strategy

### 12.1 Unit Tests

```python
import pytest
from app.services.embeddings import EmbeddingsService

@pytest.mark.asyncio
async def test_embeddings_service():
    service = EmbeddingsService()
    texts = ["test text"]
    embeddings = await service.embed(texts)
    
    assert len(embeddings) == 1
    assert embeddings[0].shape == (384,)  # bge-small dimension
```

### 12.2 Integration Tests

```python
@pytest.mark.asyncio
async def test_document_upload_flow():
    # Upload document
    response = await client.post(
        "/api/v1/documents/upload",
        files={"file": test_file}
    )
    assert response.status_code == 200
    
    # Check indexing
    document_id = response.json()["document_id"]
    await asyncio.sleep(2)  # Wait for indexing
    
    # Search
    search_response = await client.post(
        "/api/v1/search/hybrid",
        json={"query": "test query", "top_k": 5}
    )
    assert len(search_response.json()["results"]) > 0
```

### 12.3 Load Tests

```python
from locust import HttpUser, task, between

class ChatbotUser(HttpUser):
    wait_time = between(1, 3)
    
    @task
    def chat_completion(self):
        self.client.post(
            "/api/v1/chat/completions",
            json={"message": "What is contract law?"}
        )
```

---

## 13. Migration Paths

### 13.1 Database Migration

```python
# SQLite to PostgreSQL migration script
async def migrate_sqlite_to_postgresql():
    # 1. Export SQLite data
    sqlite_data = await export_sqlite_data()
    
    # 2. Create PostgreSQL schema
    await create_postgresql_schema()
    
    # 3. Import data
    await import_to_postgresql(sqlite_data)
    
    # 4. Update configuration
    settings.DATABASE_TYPE = "postgresql"
    settings.DATABASE_URL = "postgresql://..."
```

### 13.2 Vector DB Migration

```python
# FAISS to Qdrant migration script
async def migrate_faiss_to_qdrant():
    # 1. Load FAISS index
    faiss_index = load_faiss_index()
    
    # 2. Initialize Qdrant client
    qdrant_client = QdrantClient(...)
    
    # 3. Create collection
    qdrant_client.create_collection(...)
    
    # 4. Transfer vectors
    for vector_id, vector in faiss_index.iterate():
        qdrant_client.upsert(
            collection_name="documents",
            points=[PointStruct(id=vector_id, vector=vector)]
        )
    
    # 5. Update configuration
    settings.VECTOR_DB_TYPE = "qdrant"
```

---

## 14. Deployment Configuration

### 14.1 Environment Variables

```bash
# .env.example
APP_NAME=Legal AI Chatbot
DEBUG=false

# Database
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite:///./legal_ai.db

# Vector Database
VECTOR_DB_TYPE=faiss
FAISS_INDEX_PATH=./data/faiss_index

# Storage
STORAGE_TYPE=filesystem
STORAGE_PATH=./data/storage

# LLM
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=llama3.2:3b

# Security
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=15

# Logging
LOG_LEVEL=INFO
LOG_FILE=./logs/app.log
```

### 14.2 Docker Configuration

```dockerfile
# Dockerfile for backend
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=sqlite:///./data/legal_ai.db
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs

  ollama:
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"

volumes:
  ollama_data:
```

---

## 15. Monitoring Metrics

### 15.1 Metrics Collection

```python
from prometheus_client import Counter, Histogram, Gauge

# Request metrics
request_count = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

request_duration = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

# Business metrics
document_processed = Counter(
    'documents_processed_total',
    'Total documents processed',
    ['status']
)

chat_requests = Counter(
    'chat_requests_total',
    'Total chat requests',
    ['model']
)

# System metrics
memory_usage = Gauge(
    'memory_usage_bytes',
    'Memory usage in bytes'
)

vector_index_size = Gauge(
    'vector_index_size',
    'Number of vectors in index'
)
```

---

## 16. Conclusion

This LLD provides detailed technical specifications for implementing the Legal AI Chatbot Platform. The design emphasizes:

- **Abstraction layers** for easy migration between development and production tools
- **Memory efficiency** for 4GB RAM systems
- **Async processing** for non-blocking operations
- **Production-ready** security and error handling
- **Scalable architecture** that can grow with requirements

All components follow SOLID principles and use dependency injection for testability and maintainability.
