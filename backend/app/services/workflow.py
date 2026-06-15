"""Workflow service interface for abstracting workflow operations."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from uuid import UUID


class WorkflowIntent:
    """Detected intent from user query."""
    def __init__(
        self,
        intent_type: str,
        confidence: float,
        parameters: Dict[str, Any]
    ):
        self.intent_type = intent_type
        self.confidence = confidence
        self.parameters = parameters


class IWorkflowService(ABC):
    """Abstract base class for workflow operations."""

    @abstractmethod
    async def classify_intent(
        self,
        query: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> WorkflowIntent:
        """Classify the intent of a user query.
        
        Args:
            query: The user query
            conversation_history: Optional conversation history for context
            
        Returns:
            WorkflowIntent with detected intent
        """
        pass

    @abstractmethod
    async def route_request(
        self,
        intent: WorkflowIntent,
        query: str,
        user_id: UUID
    ) -> Dict[str, Any]:
        """Route request to appropriate service based on intent.
        
        Args:
            intent: The classified intent
            query: The user query
            user_id: ID of the user
            
        Returns:
            Response from the routed service
        """
        pass

    @abstractmethod
    async def execute_workflow(
        self,
        workflow_name: str,
        parameters: Dict[str, Any],
        user_id: UUID
    ) -> Dict[str, Any]:
        """Execute a multi-step workflow.
        
        Args:
            workflow_name: Name of the workflow to execute
            parameters: Parameters for the workflow
            user_id: ID of the user
            
        Returns:
            Workflow execution result
        """
        pass

    @abstractmethod
    def get_available_workflows(self) -> List[str]:
        """Get list of available workflows."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check workflow service health."""
        pass
