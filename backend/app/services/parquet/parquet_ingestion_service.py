"""Parquet ingestion service with lazy loading using PyArrow."""

import pyarrow.parquet as pq
import pyarrow as pa
from pathlib import Path
from typing import List, Dict, Any, Optional, Iterator
import asyncio
from datetime import datetime

from app.core.config import settings


class ParquetIngestionService:
    """Service for ingesting parquet files with lazy loading for memory efficiency."""
    
    def __init__(
        self,
        raw_path: str = None,
        processed_path: str = None,
        curated_path: str = None
    ):
        self.raw_path = Path(raw_path or settings.DATA_RAW_PATH)
        self.processed_path = Path(processed_path or settings.DATA_PROCESSED_PATH)
        self.curated_path = Path(curated_path or settings.DATA_CURATED_PATH)
        
        # Create directories if they don't exist
        self.raw_path.mkdir(parents=True, exist_ok=True)
        self.processed_path.mkdir(parents=True, exist_ok=True)
        self.curated_path.mkdir(parents=True, exist_ok=True)
    
    async def discover_parquet_files(self, layer: str = "raw") -> List[Path]:
        """Discover parquet files in a specific layer directory."""
        base_path = self._get_layer_path(layer)
        return list(base_path.glob("*.parquet"))
    
    def _get_layer_path(self, layer: str) -> Path:
        """Get the path for a specific layer."""
        if layer == "raw":
            return self.raw_path
        elif layer == "processed":
            return self.processed_path
        elif layer == "curated":
            return self.curated_path
        else:
            raise ValueError(f"Unknown layer: {layer}")
    
    async def get_parquet_schema(self, file_path: Path) -> Dict[str, str]:
        """Get schema of a parquet file without loading data."""
        try:
            parquet_file = pq.ParquetFile(file_path)
            schema = parquet_file.schema_arrow
            return {field.name: str(field.type) for field in schema}
        except Exception as e:
            raise RuntimeError(f"Failed to read schema from {file_path}: {e}")
    
    async def validate_parquet_columns(
        self,
        file_path: Path,
        required_columns: List[str]
    ) -> bool:
        """Validate that parquet file has required columns."""
        schema = await self.get_parquet_schema(file_path)
        return all(col in schema for col in required_columns)
    
    async def lazy_read_parquet(
        self,
        file_path: Path,
        columns: Optional[List[str]] = None,
        filters: Optional[List[tuple]] = None,
        batch_size: int = 1000
    ) -> Iterator[Dict[str, Any]]:
        """
        Lazy read parquet file in batches.
        
        Args:
            file_path: Path to parquet file
            columns: Columns to read (None = all)
            filters: PyArrow filters for selective reading
            batch_size: Number of rows per batch
        
        Yields:
            Dict containing batch of rows
        """
        try:
            parquet_file = pq.ParquetFile(file_path)
            
            # Build filters if provided
            arrow_filters = None
            if filters:
                arrow_filters = pq.ParquetDataset._build_filters(filters)
            
            # Read in batches
            for batch in parquet_file.iter_batches(
                batch_size=batch_size,
                columns=columns,
                filters=arrow_filters
            ):
                # Convert to dict
                batch_dict = batch.to_pydict()
                yield batch_dict
                
        except Exception as e:
            raise RuntimeError(f"Failed to lazy read {file_path}: {e}")
    
    async def get_parquet_metadata(self, file_path: Path) -> Dict[str, Any]:
        """Get metadata about parquet file without loading data."""
        try:
            parquet_file = pq.ParquetFile(file_path)
            metadata = parquet_file.metadata
            schema_arrow = parquet_file.schema_arrow
            
            return {
                "num_rows": metadata.num_rows,
                "num_columns": len(schema_arrow),
                "file_size": file_path.stat().st_size,
                "created_at": datetime.fromtimestamp(file_path.stat().st_ctime).isoformat(),
                "modified_at": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
                "schema": {field.name: str(field.type) for field in schema_arrow}
            }
        except Exception as e:
            raise RuntimeError(f"Failed to get metadata from {file_path}: {e}")
    
    async def count_rows(self, file_path: Path, filters: Optional[List[tuple]] = None) -> int:
        """Count rows in parquet file with optional filters (lazy)."""
        try:
            parquet_file = pq.ParquetFile(file_path)
            
            if filters:
                arrow_filters = pq.ParquetDataset._build_filters(filters)
                # Use read with filters to count
                table = parquet_file.read(filters=arrow_filters)
                return len(table)
            else:
                return parquet_file.metadata.num_rows
                
        except Exception as e:
            raise RuntimeError(f"Failed to count rows in {file_path}: {e}")
    
    async def read_specific_rows(
        self,
        file_path: Path,
        row_indices: List[int],
        columns: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Read specific rows by index (memory efficient)."""
        try:
            parquet_file = pq.ParquetFile(file_path)
            
            # Read only needed rows
            table = parquet_file.read(
                columns=columns,
                row_groups=[0]  # Can optimize row group selection
            )
            
            # Select specific rows
            selected_table = table.take(row_indices)
            return selected_table.to_pydict()
            
        except Exception as e:
            raise RuntimeError(f"Failed to read specific rows from {file_path}: {e}")
    
    async def ingest_parquet_status(self) -> Dict[str, Any]:
        """Get status of all parquet files across layers."""
        status = {
            "raw": [],
            "processed": [],
            "curated": []
        }
        
        for layer in ["raw", "processed", "curated"]:
            files = await self.discover_parquet_files(layer)
            for file_path in files:
                try:
                    metadata = await self.get_parquet_metadata(file_path)
                    status[layer].append({
                        "filename": file_path.name,
                        **metadata
                    })
                except Exception as e:
                    status[layer].append({
                        "filename": file_path.name,
                        "error": str(e)
                    })
        
        return status
    
    async def health_check(self) -> bool:
        """Check parquet ingestion service health."""
        try:
            # Check if directories exist
            return all(
                path.exists() and path.is_dir()
                for path in [self.raw_path, self.processed_path, self.curated_path]
            )
        except Exception:
            return False