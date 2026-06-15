# High-Level Design (HLD) - Legal AI Chatbot Platform

## 1. System Overview

The Legal AI Chatbot Platform is an enterprise-grade legal assistant system that provides intelligent document analysis, legal guidance, and conversational AI capabilities. The system is designed with abstraction layers to support seamless migration from lightweight development tools to production-grade infrastructure.

### 1.1 Core Objectives

- Provide accurate legal information retrieval using RAG (Retrieval-Augmented Generation)
- Support multiple document formats (PDF, DOCX, images with OCR)
- Enable hybrid search (vector + keyword) for comprehensive results
- Maintain low memory footprint for 4GB RAM development environments
- Support easy scalability to production infrastructure
- Ensure security with JWT authentication and role-based access

### 1.2 Design Principles

- **Abstraction First**: All components use interfaces for easy migration
- **Memory Efficient**: Optimized for low-RAM environments
- **Async Processing**: Non-blocking operations throughout
- **Lazy Loading**: Load resources only when needed
- **Production Ready**: Enterprise-grade despite lightweight tools

---

## 2. Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend Layer                          │
│  (Next.js + React + Floating Chatbot Widget)               │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    API Gateway Layer                        │
│              (FastAPI + JWT Auth + Rate Limiting)          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Service Layer                             │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐  │
│  │   LLM    │Embeddings│ Reranker │   RAG    │ Document │  │
│  │ Service  │ Service  │ Service  │ Pipeline │ Service  │  │
│  └──────────┴──────────┴──────────┴──────────┴──────────┘  │
│  ┌──────────┬──────────┬──────────┬──────────┐              │
│  │ Workflow │  Auth    │  Search  │  Cache   │              │
│  │ Router   │ Service  │ Service  │ Service  │              │
│  └──────────┴──────────┴──────────┴──────────┘              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                Repository Layer (Abstractions)               │
│  ┌──────────┬──────────┬──────────┬──────────┐              │
│  │ Database │  Vector  │  Storage │  Search  │              │
│  │ Repository│ Repository│ Repository│ Repository│          │
│  └──────────┴──────────┴──────────┴──────────┘              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  Adapter Layer (Implementations)            │
│  ┌──────────┬──────────┬──────────┬──────────┐              │
│  │ SQLite/  │  FAISS/  │  Files/  │  PG FTS/ │              │
│  │PostgreSQL│  Qdrant  │  MinIO   │OpenSearch│              │
│  └──────────┴──────────┴──────────┴──────────┘              │
│  ┌──────────┬──────────┐                                    │
│  │ Tesseract│ PaddleOCR│ (Future)                          │
│  └──────────┴──────────┘                                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Infrastructure Layer                      │
│  ┌──────────┬──────────┬──────────┬──────────┐              │
│  │  Ollama  │  Redis   │  Docker  │  NGINX   │              │
│  │  (LLM)   │ (Cache)  │  (Container)│ (Proxy) │              │
│  └──────────┴──────────┴──────────┴──────────┘              │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Component Overview

### 3.1 Frontend Layer

**Technology**: Next.js 14+ with React 18+, TypeScript

**Components**:
- **Floating Chatbot Widget**: Easelaw-style bottom-right floating assistant
- **Chat Interface**: Real-time messaging with typing indicators
- **Document Upload**: Drag-and-drop file upload with progress
- **Response Display**: Formatted legal responses with citations
- **Admin Dashboard**: Document management and analytics

**Key Features**:
- Server-side rendering (SSR) for SEO
- Static site generation (SSG) for performance
- WebSocket connection for real-time updates
- Responsive design (mobile-first)

### 3.2 API Gateway Layer

**Technology**: FastAPI with Python 3.11+

**Components**:
- **Authentication**: JWT-based auth with refresh tokens
- **Authorization**: Role-based access control (RBAC)
- **Rate Limiting**: Token bucket algorithm
- **Request Validation**: Pydantic models
- **CORS**: Configurable CORS middleware
- **Logging**: Structured JSON logging

**Endpoints**:
- `/api/v1/chat` - Chat completion
- `/api/v1/documents` - Document CRUD operations
- `/api/v1/search` - Hybrid search
- `/api/v1/auth` - Authentication
- `/api/v1/admin` - Admin operations

### 3.3 Service Layer

#### 3.3.1 LLM Service
- **Primary**: Llama 3.2 3B Instruct (via Ollama)
- **Fallback**: Phi-3 Mini 4K Instruct
- **Future**: Llama 3 8B, Qwen 3 8B, DeepSeek 8B
- **Features**: Model switching, streaming responses, context management

#### 3.3.2 Embeddings Service
- **Model**: bge-small-en-v1.5 (384 dimensions)
- **Future**: bge-m3, openai-embeddings
- **Features**: Batch processing, caching, async operations

#### 3.3.3 Reranker Service
- **Model**: Cross-encoder/ms-marco-MiniLM-L-6-v2
- **Future**: bge-reranker-base, cohere-rerank
- **Features**: Score normalization, threshold filtering

#### 3.3.4 RAG Pipeline
- **Hybrid Search**: Vector + Keyword search fusion
- **Context Building**: Dynamic context window management
- **Citation Generation**: Source attribution
- **Query Expansion**: Multi-query generation

#### 3.3.5 Document Service
- **Parsers**: PDF (PyMuPDF), DOCX (python-docx)
- **OCR**: Tesseract (lightweight), PaddleOCR (future)
- **Chunking**: Semantic chunking with overlap
- **Indexing**: Async background processing

#### 3.3.6 Workflow Router
- **Intent Classification**: Query type detection
- **Route Selection**: Chat, Search, Document Analysis
- **Multi-step Workflows**: Complex task orchestration
- **Future**: LangGraph integration

### 3.4 Repository Layer (Abstractions)

All repositories implement interfaces for easy migration:

#### 3.4.1 Database Repository
- **Interface**: `IDatabaseRepository`
- **Dev**: SQLite
- **Prod**: PostgreSQL
- **Operations**: User management, sessions, metadata

#### 3.4.2 Vector Repository
- **Interface**: `IVectorRepository`
- **Dev**: FAISS (local files)
- **Prod**: Qdrant (distributed)
- **Operations**: Insert, search, delete, update

#### 3.4.3 Storage Repository
- **Interface**: `IStorageRepository`
- **Dev**: Local filesystem
- **Prod**: MinIO (S3-compatible)
- **Operations**: Upload, download, delete, list

#### 3.4.4 Search Repository
- **Interface**: `ISearchRepository`
- **Dev**: PostgreSQL Full Text Search
- **Prod**: OpenSearch
- **Operations**: Index, search, autocomplete

### 3.5 Adapter Layer (Implementations)

Concrete implementations of repository interfaces:

- **FAISS Adapter**: Local vector storage with HNSW index
- **Qdrant Adapter**: (Future) Distributed vector database
- **Filesystem Adapter**: Local file storage
- **MinIO Adapter**: (Future) S3-compatible object storage
- **PostgreSQL FTS Adapter**: Full-text search with GIN indexes
- **OpenSearch Adapter**: (Future) Elasticsearch-compatible search
- **Tesseract Adapter**: OCR for scanned documents
- **PaddleOCR Adapter**: (Future) Advanced OCR

### 3.6 Infrastructure Layer

#### 3.6.1 LLM Runtime
- **Ollama**: Local LLM inference server
- **Models**: Llama 3.2 3B, Phi-3 Mini
- **Features**: Model management, API endpoint

#### 3.6.2 Caching Layer
- **Dev**: In-memory (optional Redis)
- **Prod**: Redis with persistence
- **Use Cases**: Embeddings cache, response cache, session cache

#### 3.6.3 Containerization
- **Docker**: Service containerization
- **Docker Compose**: Multi-service orchestration
- **Optimization**: Multi-stage builds, layer caching

#### 3.6.4 Reverse Proxy
- **Dev**: Optional NGINX
- **Prod**: NGINX with SSL termination
- **Features**: Load balancing, static file serving, rate limiting

---

## 4. Data Flow

### 4.1 Chat Request Flow

```
User Query (Frontend)
    ↓
WebSocket/HTTP Request
    ↓
API Gateway (Auth + Validation)
    ↓
Workflow Router (Intent Classification)
    ↓
RAG Pipeline
    ├─→ Embedding Service (Query → Vector)
    ├─→ Vector Repository (Semantic Search)
    ├─→ Search Repository (Keyword Search)
    ├─→ Reranker Service (Result Fusion)
    └─→ Context Builder
    ↓
LLM Service (Response Generation)
    ↓
Response Formatter (Citations + Formatting)
    ↓
API Gateway
    ↓
Frontend (Display)
```

### 4.2 Document Upload Flow

```
File Upload (Frontend)
    ↓
API Gateway (Auth + Validation)
    ↓
Storage Repository (Save File)
    ↓
Document Service (Parse + Extract)
    ├─→ PDF Parser (PyMuPDF)
    ├─→ DOCX Parser (python-docx)
    └─→ OCR Adapter (Tesseract)
    ↓
Chunking Service (Split into segments)
    ↓
Embedding Service (Generate vectors)
    ├─→ Vector Repository (Index vectors)
    └─→ Search Repository (Index text)
    ↓
Database Repository (Save metadata)
    ↓
Response (Success + Document ID)
```

---

## 5. Security Architecture

### 5.1 Authentication

- **JWT Tokens**: Access tokens (15 min) + Refresh tokens (7 days)
- **Password Hashing**: bcrypt with salt
- **Multi-factor**: Optional TOTP support
- **Session Management**: Redis-backed sessions

### 5.2 Authorization

- **Role-Based Access Control (RBAC)**:
  - Admin: Full access
  - User: Chat + Document upload
  - Viewer: Read-only access
- **API Key Authentication**: For service-to-service communication
- **Scope-based Permissions**: Granular access control

### 5.3 Data Security

- **Encryption at Rest**: AES-256 for sensitive data
- **Encryption in Transit**: TLS 1.3
- **PII Redaction**: Automatic redaction in logs
- **Data Retention**: Configurable retention policies

### 5.4 Rate Limiting

- **Per-user limits**: Configurable requests/minute
- **IP-based limits**: DDoS protection
- **Token bucket algorithm**: Fair resource allocation

---

## 6. Scalability Strategy

### 6.1 Horizontal Scaling

- **Stateless Services**: FastAPI instances can be scaled
- **Load Balancing**: NGINX round-robin
- **Database Connection Pooling**: Efficient resource usage
- **Redis Cluster**: Distributed caching (future)

### 6.2 Vertical Scaling Path

**Development (4GB RAM)**:
- FAISS (local)
- SQLite
- Llama 3.2 3B
- Filesystem storage

**Production (16GB+ RAM)**:
- Qdrant (distributed)
- PostgreSQL
- Llama 3 8B
- MinIO
- OpenSearch
- Redis Cluster

### 6.3 Migration Strategy

All migrations require only configuration changes:

1. **Vector DB**: Change `VECTOR_DB_TYPE` in config
2. **Database**: Change `DATABASE_TYPE` in config
3. **Storage**: Change `STORAGE_TYPE` in config
4. **Search**: Change `SEARCH_TYPE` in config
5. **LLM**: Change `LLM_MODEL` in config
6. **OCR**: Change `OCR_ENGINE` in config

No code changes required for basic migrations.

---

## 7. Monitoring & Observability

### 7.1 Logging

- **Structured Logging**: JSON format with timestamps
- **Log Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Log Rotation**: Daily rotation with retention
- **Centralized Logging**: Loki (future)

### 7.2 Metrics

- **Application Metrics**: Request latency, error rates, throughput
- **System Metrics**: CPU, memory, disk usage
- **Business Metrics**: Active users, documents processed
- **Prometheus**: Metrics collection (future)
- **Grafana**: Visualization dashboards (future)

### 7.3 Tracing

- **Distributed Tracing**: OpenTelemetry (future)
- **Request Correlation**: Trace IDs across services
- **Performance Profiling**: Slow query detection

---

## 8. Deployment Architecture

### 8.1 Development Deployment

```
┌─────────────────────────────────────┐
│         Docker Compose              │
│  ┌──────────┬──────────┬──────────┐ │
│  │ FastAPI  │  Ollama  │  SQLite  │ │
│  │  (Port   │  (Port   │  (File)  │ │
│  │   8000)  │  11434)  │          │ │
│  └──────────┴──────────┴──────────┘ │
│  ┌──────────┬──────────┐            │
│  │ Next.js  │  FAISS   │            │
│  │  (Port   │  (Files) │            │
│  │   3000)  │          │            │
│  └──────────┴──────────┘            │
└─────────────────────────────────────┘
```

### 8.2 Production Deployment

```
┌─────────────────────────────────────────────┐
│              NGINX (SSL Termination)         │
└─────────────────────────────────────────────┘
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
┌──────────────┐      ┌──────────────┐
│  FastAPI xN  │      │  Next.js xN  │
│  (Auto-scaled)│     │  (CDN)       │
└──────────────┘      └──────────────┘
        │                       │
        └───────────┬───────────┘
                    ▼
        ┌───────────────────────┐
        │   PostgreSQL Cluster  │
        └───────────────────────┘
        ┌───────────────────────┐
        │      Qdrant Cluster   │
        └───────────────────────┘
        ┌───────────────────────┐
        │      MinIO Cluster    │
        └───────────────────────┘
        ┌───────────────────────┐
        │      Redis Cluster    │
        └───────────────────────┘
        ┌───────────────────────┐
        │    OpenSearch Cluster │
        └───────────────────────┘
```

---

## 9. Technology Stack Summary

| Component | Development | Production | Migration Path |
|-----------|-------------|------------|----------------|
| LLM Runtime | Ollama (Llama 3.2 3B) | Ollama (Llama 3 8B) | Config change |
| Embeddings | bge-small-en-v1.5 | bge-m3 | Config change |
| Reranker | ms-marco-MiniLM | bge-reranker-base | Config change |
| Vector DB | FAISS (local) | Qdrant | Config change |
| Database | SQLite | PostgreSQL | Config change |
| Storage | Filesystem | MinIO | Config change |
| Search | PostgreSQL FTS | OpenSearch | Config change |
| OCR | Tesseract | PaddleOCR | Config change |
| Cache | In-memory | Redis | Config change |
| Frontend | Next.js | Next.js | No change |
| Backend | FastAPI | FastAPI | No change |

---

## 10. Non-Functional Requirements

### 10.1 Performance

- **Response Time**: < 2s for chat responses
- **Throughput**: 100+ concurrent users
- **Indexing Time**: < 30s per document
- **Search Latency**: < 500ms

### 10.2 Reliability

- **Uptime**: 99.5% (development), 99.9% (production)
- **Error Handling**: Graceful degradation
- **Backup**: Daily automated backups
- **Disaster Recovery**: RTO < 4 hours, RPO < 1 hour

### 10.3 Scalability

- **Users**: Support 10K+ concurrent users
- **Documents**: Support 1M+ documents
- **Storage**: Support 10TB+ document storage
- **Horizontal Scaling**: Stateless services

### 10.4 Security

- **Authentication**: JWT with refresh tokens
- **Authorization**: RBAC with fine-grained permissions
- **Encryption**: TLS 1.3 + AES-256
- **Compliance**: GDPR-ready architecture

---

## 11. Development Workflow

### 11.1 Local Development

1. Clone repository
2. Run `docker-compose up -d` (minimal services)
3. Install Python dependencies: `pip install -r requirements.txt`
4. Install Node dependencies: `npm install`
5. Run backend: `uvicorn app.main:app --reload`
6. Run frontend: `npm run dev`
7. Access: `http://localhost:3000`

### 11.2 Testing

- **Unit Tests**: pytest with coverage
- **Integration Tests**: Docker Compose test environment
- **E2E Tests**: Playwright for frontend
- **Load Tests**: Locust for performance

### 11.3 CI/CD Pipeline

1. **Lint**: Black, flake8, ESLint
2. **Test**: pytest + coverage
3. **Build**: Docker multi-stage build
4. **Security**: Dependency scanning
5. **Deploy**: Automated deployment to staging/production

---

## 12. Migration Checklist

When migrating from development to production:

- [ ] Update configuration files
- [ ] Migrate SQLite to PostgreSQL
- [ ] Migrate FAISS to Qdrant
- [ ] Migrate filesystem to MinIO
- [ ] Migrate PostgreSQL FTS to OpenSearch
- [ ] Upgrade LLM model
- [ ] Configure Redis cluster
- [ ] Set up NGINX reverse proxy
- [ ] Configure SSL certificates
- [ ] Set up monitoring (Prometheus + Grafana)
- [ ] Configure log aggregation (Loki)
- [ ] Set up backup automation
- [ ] Configure CDN for frontend
- [ ] Load test the system
- [ ] Update documentation

---

## 13. Future Enhancements

### 13.1 Short-term (3-6 months)

- Multi-language support
- Advanced document analysis (summarization, comparison)
- Integration with legal databases
- Voice input/output
- Mobile applications (iOS/Android)

### 13.2 Long-term (6-12 months)

- Custom fine-tuned legal models
- Advanced workflow automation
- Integration with court systems
- AI-powered contract review
- Predictive legal analytics

---

## 14. Conclusion

This HLD provides a comprehensive overview of the Legal AI Chatbot Platform architecture. The system is designed with abstraction layers to support seamless migration from lightweight development tools to production-grade infrastructure. The architecture prioritizes memory efficiency for 4GB RAM systems while maintaining scalability for future production deployments.

All components follow best practices for security, performance, and maintainability. The system is production-ready despite using lightweight tools in development mode.
