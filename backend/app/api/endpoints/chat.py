"""Isolated Chat endpoints with valid model timestamps to satisfy Pydantic validation."""

from fastapi import APIRouter, Depends, HTTPException, status
from uuid import UUID, uuid4
from typing import Optional, List
from datetime import datetime

from app.models.conversation import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    Conversation,
    Message
)

router = APIRouter()

def get_mock_user():
    return {"user_id": "123e4567-e89b-12d3-a456-426614174000"} 

# In-memory storage to simulate our database behavior locally
MOCK_CONVERSATIONS = {}
MOCK_MESSAGES = {}

@router.post("/completions", response_model=ChatCompletionResponse)
async def chat_completion(
    request: ChatCompletionRequest,
    current_user: dict = Depends(get_mock_user)
):
    """Generate chat completion using an isolated mock system with timestamps."""
    user_id = current_user["user_id"]
    conv_id = request.conversation_id or uuid4()
    now = datetime.utcnow()
    
    # Simulate get or create conversation with required Pydantic fields
    if str(conv_id) not in MOCK_CONVERSATIONS:
        MOCK_CONVERSATIONS[str(conv_id)] = Conversation(
            id=conv_id,
            user_id=UUID(user_id),
            title=f"Chat about {request.message[:15]}...",
            created_at=now,
            updated_at=now
        )
        MOCK_MESSAGES[str(conv_id)] = []

    # Simulate saving user message
    user_msg_id = uuid4()
    MOCK_MESSAGES[str(conv_id)].append(
        Message(
            id=user_msg_id, 
            conversation_id=conv_id, 
            role="user", 
            content=request.message,
            created_at=now
        )
    )
    
    # Generate static, reliable mock text response
    mock_answer = f"Hello! The backend has safely bypassed the broken PyTorch/RAG components. You asked: '{request.message}'"
    
    # ADDED: document_id included here to prevent frontend .slice() runtime crashes
    mock_citations = [{
        "source": "Static Bypass System", 
        "page": 1,
        "document_id": "doc-mock-8723-xyz"
    }]
    
    # Simulate saving assistant response
    asst_msg_id = uuid4()
    MOCK_MESSAGES[str(conv_id)].append(
        Message(
            id=asst_msg_id, 
            conversation_id=conv_id, 
            role="assistant", 
            content=mock_answer, 
            citations=mock_citations,
            created_at=now
        )
    )
    
    return ChatCompletionResponse(
        message_id=asst_msg_id,
        conversation_id=conv_id,
        content=mock_answer,
        citations=mock_citations,
        model_used="Mock-Bypass-LLM"
    )

@router.get("/conversations", response_model=List[Conversation])
async def get_conversations(
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(get_mock_user)
):
    """Get mocked conversations."""
    return list(MOCK_CONVERSATIONS.values())[skip : skip + limit]

@router.get("/conversations/{conversation_id}", response_model=Conversation)
async def get_conversation(
    conversation_id: UUID,
    current_user: dict = Depends(get_mock_user)
):
    """Get a specific mocked conversation."""
    conv = MOCK_CONVERSATIONS.get(str(conversation_id))
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv

@router.get("/conversations/{conversation_id}/messages", response_model=List[Message])
async def get_conversation_messages(
    conversation_id: UUID,
    current_user: dict = Depends(get_mock_user)
):
    """Get mocked messages inside a conversation."""
    if str(conversation_id) not in MOCK_CONVERSATIONS:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return MOCK_MESSAGES.get(str(conversation_id), [])

@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: UUID,
    current_user: dict = Depends(get_mock_user)
):
    """Delete a mocked conversation."""
    if str(conversation_id) in MOCK_CONVERSATIONS:
        del MOCK_CONVERSATIONS[str(conversation_id)]
        del MOCK_MESSAGES[str(conversation_id)]
        return {"message": "Conversation deleted"}
    raise HTTPException(status_code=404, detail="Conversation not found")