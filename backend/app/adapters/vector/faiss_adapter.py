"""FAISS adapter for vector database operations."""

import faiss
import numpy as np
import pickle
from pathlib import Path
from typing import List, Optional, Dict, Any
from uuid import UUID
from app.repositories.vector import IVectorRepository
from dataclasses import dataclass

@dataclass
class VectorSearchResult:
    """Vector search result model."""

    chunk_id: UUID
    document_id: Optional[UUID]
    score: float
    metadata: Dict[str, Any]






class FAISSVectorRepository(IVectorRepository):
    """FAISS implementation of vector repository."""
    
    def __init__(self, index_path: str, dimension: int = 384):
        self.index_path = Path(index_path)
        self.dimension = dimension
        self.index = None
        self.id_mapping = {}  # internal_id -> UUID
        self.reverse_id_mapping = {}  # UUID -> internal_id
        self.metadata_store = {}  # internal_id -> metadata
        self._next_id = 0
        self._initialized = False
    
    async def initialize(self, dimension: int) -> None:
        """Initialize the FAISS index."""
        if self._initialized:
            return
        
        self.dimension = dimension
        
        # Try to load existing index
        if self.index_path.exists():
            await self.load_index(str(self.index_path))
        else:
            # Create new HNSW index for efficient search
            self.index = faiss.IndexHNSWFlat(self.dimension, 16)
            self.index.hnsw.efConstruction = 64
            self.index.hnsw.efSearch = 32
            self._initialized = True
    
    async def insert(
        self,
        vectors: List[np.ndarray],
        ids: List[UUID],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """Insert vectors into the FAISS index."""
        if not self._initialized:
            await self.initialize(self.dimension)
        
        if len(vectors) != len(ids):
            raise ValueError("Number of vectors must match number of IDs")
        
        # Convert to numpy array
        vectors_array = np.array(vectors).astype('float32')
        
        # Assign internal IDs
        internal_ids = list(range(self._next_id, self._next_id + len(vectors)))
        self._next_id += len(vectors)
        
        # Update mappings
        for internal_id, uuid_id in zip(internal_ids, ids):
            self.id_mapping[internal_id] = str(uuid_id)
            self.reverse_id_mapping[str(uuid_id)] = internal_id
        
        # Store metadata
        if metadata:
            for internal_id, meta in zip(internal_ids, metadata):
                self.metadata_store[internal_id] = meta
        
        # Add to index
        self.index.add(vectors_array)
        
        return True
    
    async def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorSearchResult]:
        """Search for similar vectors."""
        if not self._initialized:
            await self.initialize(self.dimension)
        
        # Ensure query vector is correct shape
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)
        
        query_vector = query_vector.astype('float32')
        
        # Search
        scores, internal_ids = self.index.search(query_vector, top_k)
        
        results = []
        for score, internal_id in zip(scores[0], internal_ids[0]):
            if internal_id == -1:  # No result
                continue
            
            uuid_str = self.id_mapping.get(internal_id)
            if not uuid_str:
                continue
            
            metadata = self.metadata_store.get(internal_id, {})
            
            # Apply filters if provided
            if filters:
                if not all(metadata.get(k) == v for k, v in filters.items()):
                    continue
            
            # Parse document_id and chunk_id from metadata
            document_id = UUID(metadata.get('document_id')) if metadata.get('document_id') else None
            chunk_id = UUID(uuid_str)
            
            results.append(VectorSearchResult(
                chunk_id=chunk_id,
                document_id=document_id,
                score=float(score),
                metadata=metadata
            ))
        
        return results
    
    async def delete(self, ids: List[UUID]) -> bool:
        """Delete vectors by IDs (requires index rebuild)."""
        if not self._initialized:
            return False
        
        # FAISS doesn't support deletion, need to rebuild index
        # For now, we'll mark as deleted in metadata
        for uuid_id in ids:
            internal_id = self.reverse_id_mapping.get(str(uuid_id))
            if internal_id in self.metadata_store:
                self.metadata_store[internal_id]['deleted'] = True
        
        return True
    
    async def delete_by_document(self, document_id: UUID) -> bool:
        """Delete all vectors for a document."""
        if not self._initialized:
            return False
        
        # Mark all chunks for this document as deleted
        for internal_id, metadata in self.metadata_store.items():
            if metadata.get('document_id') == str(document_id):
                metadata['deleted'] = True
        
        return True
    
    async def get_count(self) -> int:
        """Get total number of vectors in index."""
        if not self._initialized:
            return 0
        
        # Count non-deleted vectors
        count = 0
        for metadata in self.metadata_store.values():
            if not metadata.get('deleted', False):
                count += 1
        
        return count
    
    async def save_index(self, path: str) -> bool:
        """Save index and metadata to disk."""
        try:
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save FAISS index
            faiss.write_index(self.index, str(path))
            
            # Save mappings and metadata
            data = {
                'id_mapping': self.id_mapping,
                'reverse_id_mapping': self.reverse_id_mapping,
                'metadata_store': self.metadata_store,
                'next_id': self._next_id,
                'dimension': self.dimension
            }
            
            metadata_path = path.with_suffix('.pkl')
            with open(metadata_path, 'wb') as f:
                pickle.dump(data, f)
            
            return True
        except Exception as e:
            print(f"Error saving index: {e}")
            return False
    
    async def load_index(self, path: str) -> bool:
        """Load index and metadata from disk."""
        try:
            path = Path(path)
            
            # Load FAISS index
            self.index = faiss.read_index(str(path))
            
            # Load mappings and metadata
            metadata_path = path.with_suffix('.pkl')
            if metadata_path.exists():
                with open(metadata_path, 'rb') as f:
                    data = pickle.load(f)
                self.id_mapping = data['id_mapping']
                self.reverse_id_mapping = data['reverse_id_mapping']
                self.metadata_store = data['metadata_store']
                self._next_id = data['next_id']
                self.dimension = data['dimension']
            
            self._initialized = True
            return True
        except Exception as e:
            print(f"Error loading index: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Check FAISS index health."""
        return self._initialized and self.index is not None
