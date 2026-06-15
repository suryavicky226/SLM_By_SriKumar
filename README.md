# Legal AI Chatbot Platform

A production-ready, deployable legal AI chatbot platform built with 100% free/open-source tools. Optimized for low-memory environments (4 GB RAM) while remaining scalable for production upgrades.

## Features

- **Document Intelligence**: Upload and analyze legal documents (PDF, DOCX, images with OCR)
- **Hybrid Search**: Advanced semantic and keyword search with reranking
- **AI Assistant**: Intelligent legal guidance with source citations
- **RAG Pipeline**: Retrieval-Augmented Generation for accurate responses
- **Authentication**: JWT-based secure authentication
- **Floating Chatbot Widget**: Modern Next.js frontend with chat interface

## Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.11+)
- **LLM Runtime**: Ollama (Llama 3.2 3B)
- **Embeddings**: bge-small-en-v1.5
- **Reranker**: ms-marco-MiniLM
- **Vector DB**: FAISS (dev) / Qdrant (production path)
- **Database**: SQLite (dev) / PostgreSQL (production path)
- **Storage**: Filesystem (dev) / MinIO (production path)
- **Search**: PostgreSQL FTS (dev) / OpenSearch (production path)
- **OCR**: Tesseract

### Frontend
- **Framework**: Next.js 14
- **UI**: TailwindCSS, Lucide Icons
- **State Management**: React Hooks

## Architecture

The platform is designed with abstraction layers to facilitate easy migration from lightweight development tools to production-grade infrastructure:

- **Repository Layer**: Abstract interfaces for database, vector, storage, and search operations
- **Adapter Layer**: Concrete implementations (FAISS, filesystem, PostgreSQL FTS, Tesseract)
- **Service Layer**: Business logic for LLM, embeddings, reranker, RAG, document, and workflow

See [HLD.md](docs/architecture/HLD.md) for high-level design and [LLD.md](docs/architecture/LLD.md) for low-level design.

## Prerequisites

- Python 3.11+
- Node.js 18+
- Ollama (for LLM runtime)
- Tesseract OCR (for image text extraction)

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd CHATBOT_DATALAKES
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
copy .env.example .env

# Edit .env with your configuration , code .env
nano .env
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Copy environment file
cp .env.example .env.local

# Edit .env.local with your configuration
nano .env.local
```

### 4. Install Ollama

```bash
# Install Ollama from https://ollama.ai
# Pull the required model
ollama pull llama3.2:3b
```

### 5. Install Tesseract OCR

**Ubuntu/Debian:**
```bash
sudo apt-get install tesseract-ocr tesseract-ocr-eng
```

**macOS:**
```bash
brew install tesseract
```

**Windows:**
Download from https://github.com/UB-Mannheim/tesseract/wiki

## Running the Application

### Development Mode

**Backend:**
```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend:**
```bash
cd frontend
npm run dev
```

Access the application at:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Docker Mode

**Development (minimal resources):**
```bash
cd docker
docker-compose -f docker-compose.dev.yml up
```

**Production:**
```bash
cd docker
docker-compose up
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login user
- `POST /api/v1/auth/refresh` - Refresh access token

### Chat
- `POST /api/v1/chat/completions` - Send chat message
- `GET /api/v1/chat/conversations` - Get user conversations
- `GET /api/v1/chat/conversations/{id}` - Get specific conversation
- `GET /api/v1/chat/conversations/{id}/messages` - Get conversation messages
- `DELETE /api/v1/chat/conversations/{id}` - Delete conversation

### Documents
- `POST /api/v1/documents/upload` - Upload document
- `GET /api/v1/documents` - Get user documents
- `GET /api/v1/documents/{id}` - Get specific document
- `DELETE /api/v1/documents/{id}` - Delete document
- `GET /api/v1/documents/{id}/chunks` - Get document chunks

### Search
- `POST /api/v1/search/hybrid` - Hybrid search (vector + keyword)

## Configuration

Key environment variables (see `.env.example`):

```bash
# Application
APP_NAME=Legal AI Chatbot
DEBUG=false

# Database
DATABASE_URL=sqlite:///./data/legal_ai.db

# LLM
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=llama3.2:3b

# Embeddings
EMBEDDINGS_MODEL=BAAI/bge-small-en-v1.5
EMBEDDINGS_DEVICE=cpu

# Security
SECRET_KEY=your-secret-key-change-in-production
```

## Migration to Production

The abstraction layers allow easy migration:

### Database: SQLite → PostgreSQL
Change `DATABASE_URL` and switch repository implementation

### Vector DB: FAISS → Qdrant
Switch from `FAISSVectorRepository` to `QdrantVectorRepository`

### Storage: Filesystem → MinIO
Switch from `FilesystemStorageRepository` to `MinIOStorageRepository`

### Search: PostgreSQL FTS → OpenSearch
Switch from `PostgreSQLFTSSearchRepository` to `OpenSearchRepository`

## Project Structure

```
CHATBOT_DATALAKES/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── core/           # Configuration & security
│   │   ├── models/         # Pydantic models
│   │   ├── repositories/   # Data access layer
│   │   ├── services/       # Business logic
│   │   └── adapters/       # External service adapters
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # Next.js frontend
│   ├── src/
│   │   ├── app/           # Next.js app directory
│   │   ├── components/    # React components
│   │   ├── services/      # API services
│   │   └── types/         # TypeScript types
│   ├── package.json
│   └── Dockerfile
├── docker/                 # Docker configurations
│   ├── docker-compose.yml
│   └── docker-compose.dev.yml
├── docs/                   # Documentation
│   └── architecture/
│       ├── HLD.md
│       └── LLD.md
└── README.md
```

## Security

- JWT-based authentication with access and refresh tokens
- Password hashing with bcrypt
- CORS configuration
- Rate limiting support

## Performance Optimization

- Lazy loading of models
- Async operations throughout
- Batch processing for embeddings
- Memory-efficient chunking
- Background task support

## Monitoring & Logging

- Structured JSON logging
- Health check endpoints
- Error tracking support

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License.

## Support

For issues and questions, please open an issue on the repository.

## Acknowledgments

- Built with FastAPI, Next.js, and modern open-source AI tools
- Inspired by RAG architecture patterns
- Optimized for low-resource environments
