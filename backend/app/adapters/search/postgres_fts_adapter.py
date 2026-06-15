"""PostgreSQL Full Text Search adapter for search operations."""

import aiosqlite
from typing import List, Optional, Dict, Any
from uuid import UUID
import json

from typing import List, Dict, Any
from app.repositories.search import ISearchRepository


class PostgreSQLFTSSearchRepository(ISearchRepository):
    """PostgreSQL Full Text Search implementation using SQLite with FTS."""
    
    def __init__(self, database_url: str):
        self.database_url = database_url.replace("sqlite:///", "")
        self._initialized = False
    
    async def _initialize(self):
        """Initialize FTS tables."""
        if self._initialized:
            return
        
        async with aiosqlite.connect(self.database_url) as db:
            # Enable FTS5 extension
            await db.execute("PRAGMA journal_mode=WAL")
            
            await db.executescript("""
                CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(
                    id,
                    document_id,
                    chunk_id,
                    content,
                    metadata,
                    tokenize='porter unicode61'
                );
                
                CREATE TABLE IF NOT EXISTS search_metadata (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    chunk_id TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata TEXT,
                    created_at TEXT NOT NULL
                );
                
                CREATE INDEX IF NOT EXISTS idx_search_metadata_document_id ON search_metadata(document_id);
            """)
            await db.commit()
        
        self._initialized = True
    
    async def index(
        self,
        document_id: UUID,
        chunk_id: UUID,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Index a document chunk for search."""
        await self._initialize()
        
        id_str = str(chunk_id)
        document_id_str = str(document_id)
        chunk_id_str = str(chunk_id)
        metadata_json = json.dumps(metadata) if metadata else None
        now = datetime.utcnow().isoformat()
        
        async with aiosqlite.connect(self.database_url) as db:
            # Insert into FTS table
            await db.execute(
                """
                INSERT INTO search_index (id, document_id, chunk_id, content, metadata)
                VALUES (?, ?, ?, ?, ?)
                """,
                (id_str, document_id_str, chunk_id_str, content, metadata_json)
            )
            
            # Insert into metadata table
            await db.execute(
                """
                INSERT INTO search_metadata (id, document_id, chunk_id, content, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (id_str, document_id_str, chunk_id_str, content, metadata_json, now)
            )
            
            await db.commit()
        
        return True
    
    async def search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search indexed content using FTS."""
        await self._initialize()
        
        # Build FTS query
        fts_query = query.replace('"', '""')  # Escape quotes
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            
            # Search with BM25 ranking
            cursor = await db.execute(
                """
                SELECT 
                    si.chunk_id,
                    si.document_id,
                    si.content,
                    si.metadata,
                    bm25(search_index) as score
                FROM search_index si
                WHERE search_index MATCH ?
                ORDER BY score
                LIMIT ?
                """,
                (fts_query, top_k)
            )
            
            rows = await cursor.fetchall()
        
        results = []
        for row in rows:
            metadata = json.loads(row['metadata']) if row['metadata'] else {}
            
            # Apply filters if provided
            if filters:
                if not all(metadata.get(k) == v for k, v in filters.items()):
                    continue
            
            results.append(SearchResult(
                chunk_id=UUID(row['chunk_id']),
                document_id=UUID(row['document_id']),
                content=row['content'],
                score=row['score'],
                metadata=metadata
            ))
        
        return results
    
    async def delete(self, document_id: UUID) -> bool:
        """Delete all indexed content for a document."""
        await self._initialize()
        
        document_id_str = str(document_id)
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                "DELETE FROM search_index WHERE document_id = ?",
                (document_id_str,)
            )
            await db.execute(
                "DELETE FROM search_metadata WHERE document_id = ?",
                (document_id_str,)
            )
            await db.commit()
        
        return True
    
    async def delete_chunk(self, chunk_id: UUID) -> bool:
        """Delete a specific chunk from index."""
        await self._initialize()
        
        chunk_id_str = str(chunk_id)
        
        async with aiosqlite.connect(self.database_url) as db:
            await db.execute(
                "DELETE FROM search_index WHERE chunk_id = ?",
                (chunk_id_str,)
            )
            await db.execute(
                "DELETE FROM search_metadata WHERE chunk_id = ?",
                (chunk_id_str,)
            )
            await db.commit()
        
        return True
    
    async def autocomplete(
        self,
        prefix: str,
        limit: int = 10
    ) -> List[str]:
        """Get autocomplete suggestions."""
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            db.row_factory = aiosqlite.Row
            
            cursor = await db.execute(
                """
                SELECT DISTINCT content
                FROM search_index
                WHERE content LIKE ?
                LIMIT ?
                """,
                (f"{prefix}%", limit)
            )
            
            rows = await cursor.fetchall()
        
        return [row['content'] for row in rows]
    
    async def get_count(self) -> int:
        """Get total number of indexed chunks."""
        await self._initialize()
        
        async with aiosqlite.connect(self.database_url) as db:
            cursor = await db.execute("SELECT COUNT(*) as count FROM search_index")
            row = await cursor.fetchone()
        
        return row['count'] if row else 0
    
    async def health_check(self) -> bool:
        """Check search engine health."""
        try:
            await self._initialize()
            async with aiosqlite.connect(self.database_url) as db:
                await db.execute("SELECT 1 FROM search_index LIMIT 1")
            return True
        except Exception:
            return False
