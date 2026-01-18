"""Section schemas."""
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field


class SectionCreate(BaseModel):
    """Schema for creating a section."""
    section_type: str
    section_order: int


class ReviewResultResponse(BaseModel):
    """Schema for review result response."""
    id: str
    rule_category: str
    rule_name: str
    status: str
    details: dict
    location_start: Optional[int]
    location_end: Optional[int]
    suggestion: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class SectionDraftResponse(BaseModel):
    """Schema for section draft response."""
    id: str
    version: int
    content: str
    word_count: Optional[int]
    paragraph_count: Optional[int]
    review_status: str
    review_feedback: List[Any]
    compliance_score: Optional[float]
    generated_by: str
    reviewed_by: Optional[str]
    created_at: datetime
    review_results: List[ReviewResultResponse] = []

    class Config:
        from_attributes = True


class SectionResponse(BaseModel):
    """Schema for section response."""
    id: str
    project_id: str
    section_type: str
    section_order: int
    status: str
    current_version: int
    created_at: datetime
    updated_at: datetime
    current_draft: Optional[SectionDraftResponse] = None

    class Config:
        from_attributes = True


class SectionGenerateRequest(BaseModel):
    """Schema for section generation request."""
    force_regenerate: bool = Field(default=False, description="Force regeneration even if section exists")
    custom_instructions: Optional[str] = Field(None, description="Additional instructions for generation")


class SectionGenerateResponse(BaseModel):
    """Schema for section generation response."""
    section_id: str
    section_type: str
    status: str
    content: str
    review_status: str
    compliance_score: Optional[float]
    violations: List[ReviewResultResponse]
    attempts: int
    message: str
