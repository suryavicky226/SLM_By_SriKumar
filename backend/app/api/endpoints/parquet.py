"""Parquet data management endpoints."""

from fastapi import APIRouter, HTTPException, status, Depends
from pathlib import Path
from typing import Optional, Dict, Any

from app.services.parquet import (
    ParquetIngestionService,
    LegalDataProcessor,
    ParquetEmbeddingPipeline
)
from app.dependencies import (
    get_embeddings_service,
    get_vector_repository
)
from app.services.embeddings import IEmbeddingsService
from app.repositories.vector import IVectorRepository

router = APIRouter()


@router.post("/ingest/raw")
async def ingest_raw_data(
    filename: str,
    embeddings_service: IEmbeddingsService = Depends(get_embeddings_service),
    vector_repository: IVectorRepository = Depends(get_vector_repository)
):
    """Ingest raw parquet file and process it."""
    ingestion_service = ParquetIngestionService()
    
    # Check if file exists in raw directory
    raw_path = Path(ingestion_service.raw_path) / filename
    if not raw_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File not found in raw directory: {filename}"
        )
    
    # Process the file
    processor = LegalDataProcessor(ingestion_service)
    try:
        result = await processor.process_parquet_file(raw_path)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process file: {str(e)}"
        )


@router.post("/process/legal-data")
async def process_all_legal_data():
    """Process all raw parquet files into processed chunks."""
    processor = LegalDataProcessor()
    try:
        results = await processor.process_all_raw_files()
        return {"results": results}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process legal data: {str(e)}"
        )


@router.post("/build-index")
async def build_embeddings_index(
    incremental: bool = True,
    embeddings_service: IEmbeddingsService = Depends(get_embeddings_service),
    vector_repository: IVectorRepository = Depends(get_vector_repository)
):
    """Build embeddings index for processed parquet files."""
    pipeline = ParquetEmbeddingPipeline(
        embeddings_service=embeddings_service,
        vector_repository=vector_repository
    )
    
    try:
        results = await pipeline.embed_all_processed_files(incremental=incremental)
        return {"results": results}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to build embeddings index: {str(e)}"
        )


@router.post("/reindex")
async def reindex_file(
    filename: str,
    embeddings_service: IEmbeddingsService = Depends(get_embeddings_service),
    vector_repository: IVectorRepository = Depends(get_vector_repository)
):
    """Force reindex a specific file (clear and re-embed)."""
    pipeline = ParquetEmbeddingPipeline(
        embeddings_service=embeddings_service,
        vector_repository=vector_repository
    )
    
    processed_path = Path("./data/processed") / filename
    if not processed_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File not found in processed directory: {filename}"
        )
    
    try:
        result = await pipeline.reindex_file(processed_path)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reindex file: {str(e)}"
        )


@router.get("/dataset-status")
async def get_dataset_status():
    """Get status of all parquet datasets across layers."""
    ingestion_service = ParquetIngestionService()
    
    try:
        status = await ingestion_service.ingest_parquet_status()
        return status
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dataset status: {str(e)}"
        )


@router.get("/processing-status")
async def get_processing_status():
    """Get status of processed legal data."""
    processor = LegalDataProcessor()
    
    try:
        status = await processor.get_processing_status()
        return status
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get processing status: {str(e)}"
        )


@router.get("/embedding-status")
async def get_embedding_status(
    embeddings_service: IEmbeddingsService = Depends(get_embeddings_service),
    vector_repository: IVectorRepository = Depends(get_vector_repository)
):
    """Get status of embedding pipeline."""
    pipeline = ParquetEmbeddingPipeline(
        embeddings_service=embeddings_service,
        vector_repository=vector_repository
    )
    
    try:
        status = await pipeline.get_embedding_status()
        return status
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get embedding status: {str(e)}"
        )


@router.get("/file-schema/{filename}")
async def get_file_schema(filename: str):
    """Get schema of a parquet file."""
    ingestion_service = ParquetIngestionService()
    
    # Check in raw directory
    raw_path = ingestion_service.raw_path / filename
    if raw_path.exists():
        try:
            schema = await ingestion_service.get_parquet_schema(raw_path)
            return {"filename": filename, "layer": "raw", "schema": schema}
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get schema: {str(e)}"
            )
    
    # Check in processed directory
    processed_path = ingestion_service.processed_path / filename
    if processed_path.exists():
        try:
            schema = await ingestion_service.get_parquet_schema(processed_path)
            return {"filename": filename, "layer": "processed", "schema": schema}
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get schema: {str(e)}"
            )
    
    # Check in curated directory
    curated_path = ingestion_service.curated_path / filename
    if curated_path.exists():
        try:
            schema = await ingestion_service.get_parquet_schema(curated_path)
            return {"filename": filename, "layer": "curated", "schema": schema}
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get schema: {str(e)}"
            )
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"File not found in any layer: {filename}"
    )
