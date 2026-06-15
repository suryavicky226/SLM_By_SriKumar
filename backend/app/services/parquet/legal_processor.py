"""Legal data processing pipeline (raw → processed)."""

import re  # ADDED: Essential import to prevent NameError runtime crashes!
import pyarrow.parquet as pq
import pyarrow as pa
from pathlib import Path
from typing import List, Dict, Any, Optional
import asyncio
from datetime import datetime

from .parquet_ingestion_service import ParquetIngestionService
from .legal_chunker import LegalChunker, LegalChunk


class LegalDataProcessor:
    """Process raw parquet data into processed legal chunks."""
    
    def __init__(
        self,
        ingestion_service: ParquetIngestionService = None,
        chunker: LegalChunker = None
    ):
        self.ingestion_service = ingestion_service or ParquetIngestionService()
        self.chunker = chunker or LegalChunker()
    
    async def process_parquet_file(
        self,
        file_path: Path,
        text_column: str = "text",
        output_filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a raw parquet file into processed chunks.
        
        Pipeline:
        1. Lazy read raw parquet
        2. Clean text
        3. Extract metadata
        4. Clause-aware chunking
        5. Save processed parquet
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Get metadata
        metadata = await self.ingestion_service.get_parquet_metadata(file_path)
        
        # Process in batches
        processed_chunks = []
        chunk_index = 0
        
        async for batch in self.ingestion_service.lazy_read_parquet(
            file_path,
            batch_size=100
        ):
            # Process each row in batch
            for row_dict in self._batch_to_rows(batch):
                # Safe fallback lookup if the specified column name isn't found
                raw_text = row_dict.get(text_column, "")
                
                # Clean text
                cleaned_text = self._clean_text(raw_text)
                
                if not cleaned_text:
                    continue
                
                # Update row with cleaned text
                row_dict["cleaned_text"] = cleaned_text
                
                # Chunk the text
                chunks = self.chunker.chunk_parquet_row(row_dict, text_column)
                
                # Convert chunks to dict format
                for chunk in chunks:
                    chunk_dict = {
                        "chunk_id": f"{file_path.stem}_{chunk_index}",
                        "content": chunk.content,
                        "chunk_index": chunk.chunk_index,
                        "chunk_type": chunk.chunk_type,
                        "source_file": file_path.name,
                        **chunk.metadata
                    }
                    processed_chunks.append(chunk_dict)
                    chunk_index += 1
        
        # Fallback to prevent Table compilation crashing on empty arrays
        if not processed_chunks:
            return {
                "input_file": str(file_path),
                "error": f"No chunks were processed. Is column '{text_column}' valid for this file?"
            }

        # Save processed chunks
        output_path = self.ingestion_service.processed_path / (
            output_filename or f"processed_{file_path.name}"
        )
        
        await self._save_processed_chunks(processed_chunks, output_path)
        
        return {
            "input_file": str(file_path),
            "output_file": str(output_path),
            "total_chunks": len(processed_chunks),
            "original_rows": metadata["num_rows"],
            "processed_at": datetime.utcnow().isoformat()
        }
    
    def _batch_to_rows(self, batch: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Convert pyarrow batch to list of row dictionaries."""
        if not batch:
            return []
        
        # Get number of rows
        num_rows = len(next(iter(batch.values())))
        
        # Convert to list of dicts
        rows = []
        for i in range(num_rows):
            row = {key: values[i] for key, values in batch.items()}
            rows.append(row)
        
        return rows
    
    def _clean_text(self, text: str) -> str:
        """Clean text for processing."""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep legal formatting
        text = re.sub(r'[^\w\s\.\,\;\:\-\(\)\[\]\{\}\"\']', ' ', text)
        
        # Strip
        text = text.strip()
        
        return text
    
    async def _save_processed_chunks(
        self,
        chunks: List[Dict[str, Any]],
        output_path: Path
    ) -> None:
        """Save processed chunks to parquet file."""
        try:
            # Convert to pyarrow table
            table = pa.Table.from_pydict({k: [d[k] for d in chunks] for k in chunks[0]})
            
            # Write to parquet
            pq.write_table(table, output_path)
            
        except Exception as e:
            raise RuntimeError(f"Failed to save processed chunks: {e}")
    
    async def process_all_raw_files(self) -> List[Dict[str, Any]]:
        """Process all files in raw directory matching their exact schemas."""
        raw_files = await self.ingestion_service.discover_parquet_files("raw")
        
        results = []
        for file_path in raw_files:
            # Dynamically target column mappings discovered via schema check
            target_column = "text"
            if file_path.name == "bns_raw.parquet":
                target_column = "Description"
            elif file_path.name == "raw_judgments.parquet":
                target_column = "case_text"
                
            try:
                result = await self.process_parquet_file(file_path, text_column=target_column)
                results.append(result)
            except Exception as e:
                results.append({
                    "input_file": str(file_path),
                    "error": str(e)
                })
        
        return results
    
    async def get_processing_status(self) -> Dict[str, Any]:
        """Get status of processed data."""
        processed_files = await self.ingestion_service.discover_parquet_files("processed")
        
        status = {
            "total_processed_files": len(processed_files),
            "files": []
        }
        
        for file_path in processed_files:
            try:
                metadata = await self.ingestion_service.get_parquet_metadata(file_path)
                status["files"].append({
                    "filename": file_path.name,
                    **metadata
                })
            except Exception as e:
                status["files"].append({
                    "filename": file_path.name,
                    "error": str(e)
                })
        
        return status
    
    async def health_check(self) -> bool:
        """Check legal processor health."""
        try:
            return await self.ingestion_service.health_check()
        except Exception:
            return False