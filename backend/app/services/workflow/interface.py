"""Workflow service interface."""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, Any, Optional


class WorkflowIntent(str, Enum):
    """Supported workflow intents."""

    CHAT = "chat"
    SEARCH = "search"
    DOCUMENT = "document"
    SUMMARIZE = "summarize"
    ANALYZE = "analyze"


class IWorkflowService(ABC):
    """Workflow service interface."""

    @abstractmethod
    async def detect_intent(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> WorkflowIntent:
        """Detect workflow intent."""
        pass

    @abstractmethod
    async def execute_workflow(
        self,
        intent: WorkflowIntent,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute workflow."""
        pass