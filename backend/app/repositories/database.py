"""Database repository interface for abstracting database operations."""

from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.models.user import User, UserCreate
from app.models.document import Document, DocumentCreate
from app.models.conversation import Conversation, Message


class IDatabaseRepository(ABC):
    """Abstract base class for database operations."""

    @abstractmethod
    async def create_user(self, user: UserCreate) -> User:
        """Create a new user."""
        pass

    @abstractmethod
    async def get_user_by_id(self, user_id: UUID) -> Optional[User]:
        """Get user by ID."""
        pass

    @abstractmethod
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        pass

    @abstractmethod
    async def update_user(self, user_id: UUID, **kwargs) -> Optional[User]:
        """Update user."""
        pass

    @abstractmethod
    async def delete_user(self, user_id: UUID) -> bool:
        """Delete user."""
        pass

    @abstractmethod
    async def create_document(self, document: DocumentCreate, user_id: UUID) -> Document:
        """Create a new document."""
        pass

    @abstractmethod
    async def get_document_by_id(self, document_id: UUID) -> Optional[Document]:
        """Get document by ID."""
        pass

    @abstractmethod
    async def get_documents_by_user(
        self, 
        user_id: UUID, 
        skip: int = 0, 
        limit: int = 100
    ) -> List[Document]:
        """Get documents for a user with pagination."""
        pass

    @abstractmethod
    async def update_document(self, document_id: UUID, **kwargs) -> Optional[Document]:
        """Update document."""
        pass

    @abstractmethod
    async def delete_document(self, document_id: UUID) -> bool:
        """Delete document."""
        pass

    @abstractmethod
    async def create_conversation(self, user_id: UUID, title: Optional[str] = None) -> Conversation:
        """Create a new conversation."""
        pass

    @abstractmethod
    async def get_conversation_by_id(self, conversation_id: UUID) -> Optional[Conversation]:
        """Get conversation by ID."""
        pass

    @abstractmethod
    async def get_conversations_by_user(
        self, 
        user_id: UUID, 
        skip: int = 0, 
        limit: int = 100
    ) -> List[Conversation]:
        """Get conversations for a user with pagination."""
        pass

    @abstractmethod
    async def delete_conversation(self, conversation_id: UUID) -> bool:
        """Delete conversation."""
        pass

    @abstractmethod
    async def create_message(
        self, 
        conversation_id: UUID, 
        role: str, 
        content: str,
        citations: Optional[List[dict]] = None
    ) -> Message:
        """Create a new message."""
        pass

    @abstractmethod
    async def get_messages_by_conversation(
        self, 
        conversation_id: UUID
    ) -> List[Message]:
        """Get all messages in a conversation."""
        pass

    @abstractmethod
    async def create_document_chunk(
        self,
        document_id: UUID,
        chunk_index: int,
        content: str,
        metadata: Optional[dict] = None
    ) -> UUID:
        """Create a document chunk."""
        pass

    @abstractmethod
    async def get_document_chunks(
        self,
        document_id: UUID
    ) -> List[dict]:
        """Get all chunks for a document."""
        pass

    @abstractmethod
    async def delete_document_chunks(self, document_id: UUID) -> bool:
        """Delete all chunks for a document."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check database health."""
        pass
