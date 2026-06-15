"""Incremental embedding pipeline for parquet data."""

import pyarrow.parquet as pq
import pyarrow as pa
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional, Set
import asyncio
from datetime import datetime
import hashlib

from app.services.embeddings import IEmbeddingsService
from app.repositories.vector import IVectorRepository
from app.core.config import settings


class ParquetEmbeddingPipeline:
    """Incremental embedding pipeline for parquet data."""
    
    def __init__(
        self,
        embeddings_service: IEmbeddingsService,
        vector_repository: IVectorRepository,
        embeddings_path: str = None
    ):
        self.embeddings_service = embeddings_service
        self.vector_repository = vector_repository
        self.embeddings_path = Path(embeddings_path or settings.DATA_EMBEDDINGS_PATH)
        self.embeddings_path.mkdir(parents=True, exist_ok=True)
        
        # Track embedded chunks
        self._embedded_chunks: Set[str] = set()
        self._load_embedded_chunks()
    
    def _load_embedded_chunks(self):
        """Load set of already embedded chunk IDs."""
        tracking_file = self.embeddings_path / "embedded_chunks.txt"
        if tracking_file.exists():
            with open(tracking_file, 'r') as f:
                self._embedded_chunks = set(line.strip() for line in f)
    
    def _save_embedded_chunks(self):
        """Save set of embedded chunk IDs."""
        tracking_file = self.embeddings_path / "embedded_chunks.txt"
        with open(tracking_file, 'w') as f:
            for chunk_id in self._embedded_chunks:
                f.write(f"{chunk_id}\n")
    
    def _get_chunk_hash(self, chunk: Dict[str, Any]) -> str:
        """Get hash of chunk content for change detection."""
        content = chunk.get('content', '')
        return hashlib.md5(content.encode()).hexdigest()
    
    async def embed_parquet_file(
        self,
        file_path: Path,
        content_column: str = "content",
        batch_size: int = 32,
        incremental: bool = True
    ) -> Dict[str, Any]:
        """
        Embed chunks from a parquet file incrementally.
        
        Args:
            file_path: Path to parquet file
            content_column: Column containing text content
            batch_size: Batch size for embedding
            incremental: If True, only embed new/changed chunks
        
        Returns:
            Dictionary with embedding statistics
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        parquet_file = pq.ParquetFile(file_path)
        total_rows = parquet_file.metadata.num_rows
        
        embedded_count = 0
        skipped_count = 0
        error_count = 0
        
        # Read in batches
        for batch in parquet_file.iter_batches(batch_size=batch_size):
            # Convert batch to list of dicts
            chunks = self._batch_to_chunks(batch, content_column)
            
            # Filter for incremental embedding
            if incremental:
                chunks = [c for c in chunks if c['chunk_id'] not in self._embedded_chunks]
                skipped_count = batch.num_rows - len(chunks)
            
            if not chunks:
                continue
            
            # Extract texts
            texts = [chunk['content'] for chunk in chunks]
            chunk_ids = [chunk['chunk_id'] for chunk in chunks]
            metadata_list = [chunk for chunk in chunks]
            
            try:
                # Generate embeddings
                embeddings = await self.embeddings_service.embed(texts)
                
                # Insert into vector repository
                await self.vector_repository.insert(
                    vectors=embeddings,
                    ids=chunk_ids,
                    metadata=metadata_list
                )
                
                # Track embedded chunks
                self._embedded_chunks.update(chunk_ids)
                embedded_count += len(chunks)
                
            except Exception as e:
                error_count += len(chunks)
                print(f"Error embedding batch: {e}")
        
        # Save tracking
        self._save_embedded_chunks()
        
        # Save embeddings to disk for persistence
        await self._save_embeddings_to_disk(file_path)
        
        return {
            "file": str(file_path),
            "total_rows": total_rows,
            "embedded_count": embedded_count,
            "skipped_count": skipped_count,
            "error_count": error_count,
            "incremental": incremental,
            "processed_at": datetime.utcnow().isoformat()
        }
    
    def _batch_to_chunks(self, batch: pa.Table, content_column: str) -> List[Dict[str, Any]]:
        """Convert pyarrow batch to list of chunk dictionaries."""
        chunks = []
        batch_dict = batch.to_pydict()
        
        num_rows = len(next(iter(batch_dict.values())))
        
        for i in range(num_rows):
            chunk = {
                "chunk_id": batch_dict.get("chunk_id", [])[i],
                "content": batch_dict.get(content_column, [])[i],
                "chunk_index": batch_dict.get("chunk_index", [])[i],
                "chunk_type": batch_dict.get("chunk_type", [])[i],
                "source_file": batch_dict.get("source_file", [])[i],
                "data_layer": "processed"  # Mark as processed layer
            }
            
            # Add other metadata fields
            for key, values in batch_dict.items():
                if key not in chunk:
                    chunk[key] = values[i]
            
            chunks.append(chunk)
        
        return chunks
    
    async def _save_embeddings_to_disk(self, file_path: Path) -> None:
        """Save FAISS index to disk."""
        try:
            embeddings_file = self.embeddings_path / f"{file_path.stem}_index.faiss"
            await self.vector_repository.save_index(str(embeddings_file))
        except Exception as e:
            print(f"Failed to save embeddings to disk: {e}")
    
    async def load_embeddings_from_disk(self, file_path: Path) -> bool:
        """Load FAISS index from disk."""
        try:
            embeddings_file = self.embeddings_path / f"{file_path.stem}_index.faiss"
            if embeddings_file.exists():
                await self.vector_repository.load_index(str(embeddings_file))
                return True
            return False
        except Exception as e:
            print(f"Failed to load embeddings from disk: {e}")
            return False
    
    async def embed_all_processed_files(
        self,
        incremental: bool = True
    ) -> List[Dict[str, Any]]:
        """Embed all files in processed directory."""
        processed_path = Path(settings.DATA_PROCESSED_PATH)
        parquet_files = list(processed_path.glob("*.parquet"))
        
        results = []
        for file_path in parquet_files:
            try:
                # Try to load existing embeddings
                if incremental:
                    await self.load_embeddings_from_disk(file_path)
                
                result = await self.embed_parquet_file(file_path, incremental=incremental)
                results.append(result)
            except Exception as e:
                results.append({
                    "file": str(file_path),
                    "error": str(e)
                })
        
        return results
    
    async def reindex_file(self, file_path: Path) -> Dict[str, Any]:
        """Force reindex a file (clear and re-embed)."""
        # Clear tracking for this file's chunks
        parquet_file = pq.ParquetFile(file_path)
        for batch in parquet_file.iter_batches(batch_size=100):
            batch_dict = batch.to_pydict()
            chunk_ids = batch_dict.get("chunk_id", [])
            for chunk_id in chunk_ids:
                self._embedded_chunks.discard(chunk_id)
        
        # Re-embed
        return await self.embed_parquet_file(file_path, incremental=False)
    
    async def get_embedding_status(self) -> Dict[str, Any]:
        """Get status of embedding pipeline."""
        processed_path = Path(settings.DATA_PROCESSED_PATH)
        parquet_files = list(processed_path.glob("*.parquet"))
        
        status = {
            "total_processed_files": len(parquet_files),
            "embedded_chunks": len(self._embedded_chunks),
            "files": []
        }
        
        for file_path in parquet_files:
            try:
                metadata = await pq.ParquetFile(file_path).metadata
                embeddings_file = self.embeddings_path / f"{file_path.stem}_index.faiss"
                
                status["files"].append({
                    "filename": file_path.name,
                    "total_rows": metadata.num_rows,
                    "has_embeddings": embeddings_file.exists()
                })
            except Exception as e:
                status["files"].append({
                    "filename": file_path.name,
                    "error": str(e)
                })
        
        return status
    
    async def health_check(self) -> bool:
        """Check embedding pipeline health."""
        try:
            return (
                self.embeddings_path.exists() and
                self.embeddings_service.health_check() and
                self.vector_repository.health_check()
            )
        except Exception:
            return False
