"""Document schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    """Base document schema."""
    document_type: str = Field(..., pattern=r"^(idf_pdf|transcription_docx|claims_doc)$")


class DocumentCreate(DocumentBase):
    """Schema for creating a document record."""
    original_filename: str
    storage_path: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class DocumentUpload(BaseModel):
    """Schema for document upload request."""
    document_type: str = Field(..., pattern=r"^(idf_pdf|transcription_docx|claims_doc)$")


class DocumentResponse(BaseModel):
    """Schema for document response."""
    id: str
    project_id: str
    document_type: str
    original_filename: Optional[str]
    file_size: Optional[int]
    mime_type: Optional[str]
    has_extracted_text: bool
    metadata: dict
    created_at: datetime

    class Config:
        from_attributes = True

    @classmethod
    def from_orm_with_text_flag(cls, obj):
        """Create response with text extraction flag."""
        return cls(
            id=obj.id,
            project_id=obj.project_id,
            document_type=obj.document_type,
            original_filename=obj.original_filename,
            file_size=obj.file_size,
            mime_type=obj.mime_type,
            has_extracted_text=bool(obj.extracted_text),
            metadata=obj.metadata or {},
            created_at=obj.created_at,
        )
