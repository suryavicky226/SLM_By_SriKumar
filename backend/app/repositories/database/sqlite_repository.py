"""SQLite implementation of database repository."""

import aiosqlite
from typing import Optional, List
from uuid import UUID, uuid4
from datetime import datetime
import json


from app.models.user import User, UserCreate
from app.models.document import Document, DocumentCreate
from app.models.conversation import Conversation, Message


class SQLiteDatabaseRepository:
    """SQLite implementation of database operations."""
    
    def __init__(self, database_url: str):
        self.database_url = database_url.replace("sqlite:///", "")
        self._initialized = False
    
    async def _initialize(self):
        """Initialize database and create tables."""
        if self._initialized:
            return
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT,
                    role TEXT DEFAULT 'user',
                    is_active INTEGER DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    session_token TEXT UNIQUE NOT NULL,
                    refresh_token TEXT UNIQUE NOT NULL,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_size INTEGER,
                    mime_type TEXT,
                    document_type TEXT,
                    page_count INTEGER,
                    status TEXT DEFAULT 'processing',
                    indexed_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                
                CREATE TABLE IF NOT EXISTS document_chunks (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    metadata TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
                );
                
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    citations TEXT,
                    metadata TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );
                
                CREATE INDEX IF NOT EXISTS idx_documents_user_id ON documents(user_id);
                CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
                CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id ON document_chunks(document_id);
                CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id);
                CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages(conversation_id);
            """)
            await db.commit()
        
        self._initialized = True
    
    async def create_user(self, user: UserCreate) -> User:
        await self._initialize()
        user_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                """
                INSERT INTO users (id, email, password_hash, full_name, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, user.email, user.password, user.full_name, now, now)
            )
            await db.commit()
        
        return User(
            id=UUID(user_id),
            email=user.email,
            full_name=user.full_name,
            role="user",
            is_active=True,
            created_at=datetime.fromisoformat(now),
            updated_at=datetime.fromisoformat(now)
        )
    
    async def get_user_by_id(self, user_id: UUID) -> Optional[User]:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM users WHERE id = ?",
                (str(user_id),)
            )
            row = await cursor.fetchone()
        
        if not row:
            return None
        
        return User(
            id=UUID(row["id"]),
            email=row["email"],
            full_name=row["full_name"],
            role=row["role"],
            is_active=bool(row["is_active"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
        )
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            )
            row = await cursor.fetchone()
        
        if not row:
            return None
        
        return User(
            id=UUID(row["id"]),
            email=row["email"],
            full_name=row["full_name"],
            role=row["role"],
            is_active=bool(row["is_active"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
        )
    
    async def update_user(self, user_id: UUID, **kwargs) -> Optional[User]:
        await self._initialize()
        
        updates = []
        values = []
        for key, value in kwargs.items():
            if key in ["full_name", "role", "is_active"]:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if not updates:
            return await self.get_user_by_id(user_id)
        
        updates.append("updated_at = ?")
        values.append(datetime.utcnow().isoformat())
        values.append(str(user_id))
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                f"UPDATE users SET {', '.join(updates)} WHERE id = ?",
                values
            )
            await db.commit()
        
        return await self.get_user_by_id(user_id)
    
    async def delete_user(self, user_id: UUID) -> bool:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute("DELETE FROM users WHERE id = ?", (str(user_id),))
            await db.commit()
        
        return True
    
    async def create_document(self, document: DocumentCreate, user_id: UUID) -> Document:
        await self._initialize()
        document_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                """
                INSERT INTO documents (id, user_id, title, filename, file_path, document_type, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (document_id, str(user_id), document.title, document.filename, 
                 document.filename, document.document_type, "processing", now, now)
            )
            await db.commit()
        
        return Document(
            id=UUID(document_id),
            user_id=user_id,
            title=document.title,
            filename=document.filename,
            file_path=document.filename,
            document_type=document.document_type,
            status="processing",
            created_at=datetime.fromisoformat(now),
            updated_at=datetime.fromisoformat(now)
        )
    
    async def get_document_by_id(self, document_id: UUID) -> Optional[Document]:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM documents WHERE id = ?",
                (str(document_id),)
            )
            row = await cursor.fetchone()
        
        if not row:
            return None
        
        return Document(
            id=UUID(row["id"]),
            user_id=UUID(row["user_id"]),
            title=row["title"],
            filename=row["filename"],
            file_path=row["file_path"],
            file_size=row["file_size"],
            mime_type=row["mime_type"],
            document_type=row["document_type"],
            page_count=row["page_count"],
            status=row["status"],
            indexed_at=datetime.fromisoformat(row["indexed_at"]) if row["indexed_at"] else None,
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
        )
    
    async def get_documents_by_user(
        self, 
        user_id: UUID, 
        skip: int = 0, 
        limit: int = 100
    ) -> List[Document]:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM documents WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (str(user_id), limit, skip)
            )
            rows = await cursor.fetchall()
        
        return [
            Document(
                id=UUID(row["id"]),
                user_id=UUID(row["user_id"]),
                title=row["title"],
                filename=row["filename"],
                file_path=row["file_path"],
                file_size=row["file_size"],
                mime_type=row["mime_type"],
                document_type=row["document_type"],
                page_count=row["page_count"],
                status=row["status"],
                indexed_at=datetime.fromisoformat(row["indexed_at"]) if row["indexed_at"] else None,
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"])
            )
            for row in rows
        ]
    
    async def update_document(self, document_id: UUID, **kwargs) -> Optional[Document]:
        await self._initialize()
        
        updates = []
        values = []
        for key, value in kwargs.items():
            if key in ["title", "status", "file_size", "mime_type", "page_count", "indexed_at"]:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if not updates:
            return await self.get_document_by_id(document_id)
        
        updates.append("updated_at = ?")
        values.append(datetime.utcnow().isoformat())
        values.append(str(document_id))
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                f"UPDATE documents SET {', '.join(updates)} WHERE id = ?",
                values
            )
            await db.commit()
        
        return await self.get_document_by_id(document_id)
    
    async def delete_document(self, document_id: UUID) -> bool:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute("DELETE FROM documents WHERE id = ?", (str(document_id),))
            await db.commit()
        
        return True
    
    async def create_conversation(self, user_id: UUID, title: Optional[str] = None) -> Conversation:
        await self._initialize()
        conversation_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                """
                INSERT INTO conversations (id, user_id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (conversation_id, str(user_id), title, now, now)
            )
            await db.commit()
        
        return Conversation(
            id=UUID(conversation_id),
            user_id=user_id,
            title=title,
            created_at=datetime.fromisoformat(now),
            updated_at=datetime.fromisoformat(now)
        )
    
    async def get_conversation_by_id(self, conversation_id: UUID) -> Optional[Conversation]:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM conversations WHERE id = ?",
                (str(conversation_id),)
            )
            row = await cursor.fetchone()
        
        if not row:
            return None
        
        return Conversation(
            id=UUID(row["id"]),
            user_id=UUID(row["user_id"]),
            title=row["title"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
        )
    
    async def get_conversations_by_user(
        self, 
        user_id: UUID, 
        skip: int = 0, 
        limit: int = 100
    ) -> List[Conversation]:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM conversations WHERE user_id = ? ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (str(user_id), limit, skip)
            )
            rows = await cursor.fetchall()
        
        return [
            Conversation(
                id=UUID(row["id"]),
                user_id=UUID(row["user_id"]),
                title=row["title"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"])
            )
            for row in rows
        ]
    
    async def delete_conversation(self, conversation_id: UUID) -> bool:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute("DELETE FROM conversations WHERE id = ?", (str(conversation_id),))
            await db.commit()
        
        return True
    
    async def create_message(
        self, 
        conversation_id: UUID, 
        role: str, 
        content: str,
        citations: Optional[List[dict]] = None
    ) -> Message:
        await self._initialize()
        message_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                """
                INSERT INTO messages (id, conversation_id, role, content, citations, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (message_id, str(conversation_id), role, content, 
                 json.dumps(citations) if citations else None, now)
            )
            await db.commit()
        
        return Message(
            id=UUID(message_id),
            conversation_id=conversation_id,
            role=role,
            content=content,
            citations=citations,
            created_at=datetime.fromisoformat(now)
        )
    
    async def get_messages_by_conversation(
        self, 
        conversation_id: UUID
    ) -> List[Message]:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
                (str(conversation_id),)
            )
            rows = await cursor.fetchall()
        
        return [
            Message(
                id=UUID(row["id"]),
                conversation_id=UUID(row["conversation_id"]),
                role=row["role"],
                content=row["content"],
                citations=json.loads(row["citations"]) if row["citations"] else None,
                created_at=datetime.fromisoformat(row["created_at"])
            )
            for row in rows
        ]
    
    async def create_document_chunk(
        self,
        document_id: UUID,
        chunk_index: int,
        content: str,
        metadata: Optional[dict] = None
    ) -> UUID:
        await self._initialize()
        chunk_id = str(uuid4())
        now = datetime.utcnow().isoformat()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                """
                INSERT INTO document_chunks (id, document_id, chunk_index, content, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (chunk_id, str(document_id), chunk_index, content, 
                 json.dumps(metadata) if metadata else None, now)
            )
            await db.commit()
        
        return UUID(chunk_id)
    
    async def get_document_chunks(
        self,
        document_id: UUID
    ) -> List[dict]:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM document_chunks WHERE document_id = ? ORDER BY chunk_index",
                (str(document_id),)
            )
            rows = await cursor.fetchall()
        
        return [
            {
                "id": UUID(row["id"]),
                "document_id": UUID(row["document_id"]),
                "chunk_index": row["chunk_index"],
                "content": row["content"],
                "metadata": json.loads(row["metadata"]) if row["metadata"] else None,
                "created_at": datetime.fromisoformat(row["created_at"])
            }
            for row in rows
        ]
    
    async def delete_document_chunks(self, document_id: UUID) -> bool:
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                "DELETE FROM document_chunks WHERE document_id = ?",
                (str(document_id),)
            )
            await db.commit()
        
        return True
    
    async def health_check(self) -> bool:
        try:
            await self._initialize()
            async with aiosqlite.connect(self.database_url) as db:
                await db.execute("SELECT 1")
            return True
        except Exception:
            return False
