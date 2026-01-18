"""API Routers."""
from .tenants import router as tenants_router
from .projects import router as projects_router
from .documents import router as documents_router
from .sections import router as sections_router
from .chat import router as chat_router

__all__ = [
    "tenants_router",
    "projects_router",
    "documents_router",
    "sections_router",
    "chat_router",
]
