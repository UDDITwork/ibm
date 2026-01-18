"""Pydantic schemas for API validation."""
from .tenant import TenantCreate, TenantResponse, TenantUpdate
from .project import ProjectCreate, ProjectResponse, ProjectUpdate, ProjectList
from .document import DocumentCreate, DocumentResponse, DocumentUpload
from .section import (
    SectionCreate, SectionResponse, SectionDraftResponse,
    SectionGenerateRequest, ReviewResultResponse
)
from .chat import ChatMessage, ChatResponse

__all__ = [
    "TenantCreate", "TenantResponse", "TenantUpdate",
    "ProjectCreate", "ProjectResponse", "ProjectUpdate", "ProjectList",
    "DocumentCreate", "DocumentResponse", "DocumentUpload",
    "SectionCreate", "SectionResponse", "SectionDraftResponse",
    "SectionGenerateRequest", "ReviewResultResponse",
    "ChatMessage", "ChatResponse",
]
