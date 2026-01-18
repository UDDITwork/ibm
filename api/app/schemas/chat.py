"""Chat schemas."""
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Schema for chat message input."""
    content: str = Field(..., min_length=1)
    context: Optional[dict] = Field(default_factory=dict)


class ChatAction(BaseModel):
    """Schema for suggested chat action."""
    action_type: str  # generate_section, approve_section, regenerate_section, upload_document
    label: str
    params: dict = Field(default_factory=dict)


class ChatResponse(BaseModel):
    """Schema for chat response."""
    message: str
    message_type: str = "assistant"  # assistant, system, error
    actions: List[ChatAction] = []
    section_content: Optional[str] = None
    section_type: Optional[str] = None
    review_results: Optional[List[Any]] = None
    metadata: dict = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatHistory(BaseModel):
    """Schema for chat history."""
    messages: List[dict]
    project_id: str
    total_messages: int
