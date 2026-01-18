"""Project schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class ProjectBase(BaseModel):
    """Base project schema."""
    title: str = Field(..., min_length=1, max_length=500)
    invention_title: Optional[str] = Field(None, max_length=500)
    technology_domain: Optional[str] = Field(None, max_length=100)


class ProjectCreate(ProjectBase):
    """Schema for creating a project."""
    metadata: dict = Field(default_factory=dict)


class ProjectUpdate(BaseModel):
    """Schema for updating a project."""
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    invention_title: Optional[str] = Field(None, max_length=500)
    technology_domain: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = None
    metadata: Optional[dict] = None


class SectionStatusSummary(BaseModel):
    """Summary of section status."""
    section_type: str
    status: str
    current_version: int


class ProjectResponse(ProjectBase):
    """Schema for project response."""
    id: str
    tenant_id: str
    user_id: Optional[str]
    status: str
    vector_namespace: Optional[str]
    metadata: dict
    created_at: datetime
    updated_at: datetime
    sections: List[SectionStatusSummary] = []

    class Config:
        from_attributes = True


class ProjectList(BaseModel):
    """Schema for project list response."""
    projects: List[ProjectResponse]
    total: int
