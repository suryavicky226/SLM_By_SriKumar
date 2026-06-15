"""Document endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from uuid import UUID
from typing import Optional
import mimetypes

from app.models.document import Document, DocumentCreate, DocumentResponse
from app.dependencies import (
    get_current_user,
    get_document_service,
    get_storage_repository,
    get_database_repository
)
from app.services.document import IDocumentService
from app.repositories.storage import IStorageRepository
from app.repositories.database import IDatabaseRepository

router = APIRouter()


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    document_service: IDocumentService = Depends(get_document_service),
    storage: IStorageRepository = Depends(get_storage_repository),
    db: IDatabaseRepository = Depends(get_database_repository)
):
    """Upload and process a document."""
    user_id = current_user["user_id"]
    
    # Validate file size
    content = await file.read()
    if len(content) > 50 * 1024 * 1024:  # 50MB limit
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large (max 50MB)"
        )
    
    # Detect mime type
    mime_type = mimetypes.guess_type(file.filename)[0] or "application/octet-stream"
    
    # Create document record
    document_data = DocumentCreate(
        title=file.filename,
        filename=file.filename,
        document_type=mime_type
    )
    document = await db.create_document(document_data, user_id)
    
    # Save file to storage
    file_path = f"{user_id}/{document.id}/{file.filename}"
    await storage.upload(file_path, content)
    
    # Update document with file path
    await db.update_document(document.id, file_path=file_path, file_size=len(content), mime_type=mime_type)
    
    # Process document in background
    try:
        await document_service.process_document(
            file_path=file_path,
            mime_type=mime_type,
            document_id=document.id
        )
    except Exception as e:
        # Update status to failed
        await db.update_document(document.id, status="failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {str(e)}"
        )
    
    return await db.get_document_by_id(document.id)


@router.get("", response_model=list[DocumentResponse])
async def get_documents(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: IDatabaseRepository = Depends(get_database_repository)
):
    """Get user's documents."""
    user_id = current_user["user_id"]
    documents = await db.get_documents_by_user(user_id, skip, limit)
    
    # Filter by status if provided
    if status:
        documents = [doc for doc in documents if doc.status == status]
    
    return documents


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: IDatabaseRepository = Depends(get_database_repository)
):
    """Get a specific document."""
    user_id = current_user["user_id"]
    document = await db.get_document_by_id(document_id)
    
    if not document or document.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return document


@router.delete("/{document_id}")
async def delete_document(
    document_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: IDatabaseRepository = Depends(get_database_repository),
    storage: IStorageRepository = Depends(get_storage_repository)
):
    """Delete a document."""
    user_id = current_user["user_id"]
    document = await db.get_document_by_id(document_id)
    
    if not document or document.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Delete from storage
    if document.file_path:
        await storage.delete(document.file_path)
    
    # Delete from database (cascades to chunks)
    await db.delete_document(document_id)
    
    return {"message": "Document deleted"}


@router.get("/{document_id}/chunks")
async def get_document_chunks(
    document_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: IDatabaseRepository = Depends(get_database_repository)
):
    """Get chunks for a document."""
    user_id = current_user["user_id"]
    document = await db.get_document_by_id(document_id)
    
    if not document or document.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    chunks = await db.get_document_chunks(document_id)
    return {"chunks": chunks}
