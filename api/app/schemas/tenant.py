"""Tenant schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class TenantBase(BaseModel):
    """Base tenant schema."""
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")


class TenantCreate(TenantBase):
    """Schema for creating a tenant."""
    settings: dict = Field(default_factory=dict)


class TenantUpdate(BaseModel):
    """Schema for updating a tenant."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    settings: Optional[dict] = None


class TenantResponse(TenantBase):
    """Schema for tenant response."""
    id: str
    settings: dict
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
