"""Workflow service implementation."""

from typing import Dict, Any, Optional, List
from uuid import UUID
import re

from app.services.workflow import IWorkflowService, WorkflowIntent
from app.services.rag import IRAGService
from app.services.llm import ILLMService


class WorkflowService(IWorkflowService):
    """Workflow service for intent classification and routing."""
    
    def __init__(
        self,
        rag_service: IRAGService,
        llm_service: ILLMService
    ):
        self.rag_service = rag_service
        self.llm_service = llm_service
        self._intent_patterns = {
            "chat": [
                r"^(what|how|why|when|where|who|which|can|could|would|should|is|are|do|does|did)",
                r"^(tell|explain|describe|define|summarize)"
            ],
            "search": [
                r"^(search|find|look for|show me)",
                r".*\b(search|find|lookup)\b.*"
            ],
            "document_analysis": [
                r"^(analyze|review|compare|summarize document)",
                r".*\b(document|file|contract|agreement)\b.*(analyze|review)"
            ]
        }
    
    async def classify_intent(
        self,
        query: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> WorkflowIntent:
        """Classify the intent of a user query."""
        query_lower = query.lower().strip()
        
        # Check against patterns
        for intent_type, patterns in self._intent_patterns.items():
            for pattern in patterns:
                if re.match(pattern, query_lower, re.IGNORECASE):
                    return WorkflowIntent(
                        intent_type=intent_type,
                        confidence=0.9,
                        parameters={"query": query}
                    )
        
        # Default to chat intent
        return WorkflowIntent(
            intent_type="chat",
            confidence=0.7,
            parameters={"query": query}
        )
    
    async def route_request(
        self,
        intent: WorkflowIntent,
        query: str,
        user_id: UUID
    ) -> Dict[str, Any]:
        """Route request to appropriate service based on intent."""
        if intent.intent_type == "chat":
            return await self._handle_chat(query)
        elif intent.intent_type == "search":
            return await self._handle_search(query)
        elif intent.intent_type == "document_analysis":
            return await self._handle_document_analysis(query)
        else:
            return await self._handle_chat(query)
    
    async def _handle_chat(self, query: str) -> Dict[str, Any]:
        """Handle chat intent using RAG."""
        response = await self.rag_service.generate(query, stream=False)
        return {
            "type": "chat",
            "answer": response.answer,
            "citations": response.citations,
            "model_used": response.model_used
        }
    
    async def _handle_search(self, query: str) -> Dict[str, Any]:
        """Handle search intent."""
        retrieved_chunks = await self.rag_service.retrieve(query, top_k=10)
        return {
            "type": "search",
            "results": [
                {
                    "chunk_id": str(chunk.chunk_id),
                    "document_id": str(chunk.document_id),
                    "content": chunk.content[:200] + "...",
                    "score": chunk.score
                }
                for chunk in retrieved_chunks
            ]
        }
    
    async def _handle_document_analysis(self, query: str) -> Dict[str, Any]:
        """Handle document analysis intent."""
        # For now, treat as chat with specific context
        response = await self.rag_service.generate(query, stream=False)
        return {
            "type": "document_analysis",
            "answer": response.answer,
            "citations": response.citations,
            "model_used": response.model_used
        }
    
    async def execute_workflow(
        self,
        workflow_name: str,
        parameters: Dict[str, Any],
        user_id: UUID
    ) -> Dict[str, Any]:
        """Execute a multi-step workflow."""
        if workflow_name == "legal_research":
            return await self._legal_research_workflow(parameters, user_id)
        elif workflow_name == "document_qa":
            return await self._document_qa_workflow(parameters, user_id)
        else:
            raise ValueError(f"Unknown workflow: {workflow_name}")
    
    async def _legal_research_workflow(
        self,
        parameters: Dict[str, Any],
        user_id: UUID
    ) -> Dict[str, Any]:
        """Execute legal research workflow."""
        query = parameters.get("query")
        
        # Step 1: Retrieve relevant documents
        retrieved_chunks = await self.rag_service.retrieve(query, top_k=10)
        
        # Step 2: Generate comprehensive answer
        response = await self.rag_service.generate(query, stream=False)
        
        return {
            "workflow": "legal_research",
            "query": query,
            "answer": response.answer,
            "citations": response.citations,
            "sources_count": len(retrieved_chunks),
            "model_used": response.model_used
        }
    
    async def _document_qa_workflow(
        self,
        parameters: Dict[str, Any],
        user_id: UUID
    ) -> Dict[str, Any]:
        """Execute document Q&A workflow."""
        query = parameters.get("query")
        document_ids = parameters.get("document_ids", [])
        
        # Generate answer with specific document context
        response = await self.rag_service.generate(
            query,
            context_documents=document_ids,
            stream=False
        )
        
        return {
            "workflow": "document_qa",
            "query": query,
            "document_ids": document_ids,
            "answer": response.answer,
            "citations": response.citations,
            "model_used": response.model_used
        }
    
    def get_available_workflows(self) -> List[str]:
        """Get list of available workflows."""
        return [
            "legal_research",
            "document_qa"
        ]
    
    async def health_check(self) -> bool:
        """Check workflow service health."""
        checks = await asyncio.gather(
            self.rag_service.health_check(),
            self.llm_service.health_check(),
            return_exceptions=True
        )
        
        return all(isinstance(check, bool) and check for check in checks)
